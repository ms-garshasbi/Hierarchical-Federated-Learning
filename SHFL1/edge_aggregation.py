import os, time, tqdm, socket,shutil, json
from numpy import loadtxt
from tensorflow.keras.models import load_model
from threading import Thread

def load_config():
    """Read config.json from this script's folder or the nearest parent folder."""
    folder = os.path.dirname(os.path.abspath(__file__))
    while True:
        path = os.path.join(folder, "config.json")
        if os.path.isfile(path):
            with open(path) as f:
                return json.load(f)
        parent = os.path.dirname(folder)
        if parent == folder:
            raise FileNotFoundError("config.json not found: copy it from the repository root next to this script.")
        folder = parent

CONFIG = load_config()

number_of_devices = 2
Rpi_ip = CONFIG["rpi"]          # real device (Raspberry Pi)
SERVER_HOST = CONFIG["server"]  # cloud server
EDGE_HOST = CONFIG["edge1"]     # address this edge server listens on

def initilazation(number_of_devices):
    sign = list()
    number_of_aggregation = list()
    for i in range(number_of_devices):
        sign.append(0)
        number_of_aggregation.append(0)
    return sign, number_of_aggregation

def save_waiting_time(content,device_id):
    f = open("results/WT_"+str(device_id)+".txt", "a")
    f.write(str(content)+"\n")
    f.close()
def communication_cost_upload(file,device_id):
    size = os.path.getsize(file) 
    f = open("results/FC_upload_"+str(device_id)+".txt", "a")
    f.write(str(size)+"\n")
    f.close()
def communication_cost_download(file,device_id):
    size = os.path.getsize(file) 
    f = open("results/FC_download_"+str(device_id)+".txt", "a")
    f.write(str(size)+"\n")
    f.close()

sign, number_of_aggregation = initilazation(number_of_devices)

def device_layer(model_file_name, device_inx):
    global sign, number_of_aggregation, Rpi_ip
    start = time.time()
    while(True):
    
        if os.path.isfile("deviceModels/device_"+ str(device_inx) +".h5") == True:
            
            end = time.time()
            waiting_time = end - start
            save_waiting_time(waiting_time,device_inx)

            diff = 1
            number_of_aggregation[device_inx - 1] = number_of_aggregation[device_inx - 1] + 1
            if int(max(number_of_aggregation)) > number_of_aggregation[device_inx - 1]:
                diff = int(max(number_of_aggregation)) - number_of_aggregation[device_inx - 1] + 1
                number_of_aggregation[device_inx - 1] = max(number_of_aggregation)

            print("Model of Device " + str(device_inx) + "was received...")
            model_device = load_model("deviceModels/model/"+model_file_name)
            model_edge = load_model('model/global_model1.h5')
            
            weights_device = model_device.get_weights()
            weights_edge = model_edge.get_weights()
            L = len(weights_device)
            global_edge_weights = weights_edge
            for x in range(L):
                global_edge_weights[x] = (diff*weights_device[x] + weights_edge[x])/(diff+1) 
            model_edge.set_weights(global_edge_weights)
            while(True):
                try:
                    model_edge.save("global_model1.h5")
                    break
                except:
                    l = 1
            start = time.time()
            
            #Send aggregated edge model to devices
            if device_inx != 3:
                communication_cost_upload("global_model1.h5",device_inx)
                communication_cost_download("deviceModels/device_"+ str(device_inx) +".h5",device_inx)
                while(True):
                    try:
                        shutil.copy2("model/global_model1.h5","device"+str(device_inx)+"/global_model1.h5")
                        break
                    except:
                        pass
                os.remove("deviceModels/device_"+ str(device_inx) +".h5")
            if device_inx == 3:
                sending(Rpi_ip,5555)
                os.remove("deviceModels/device_"+ str(device_inx) +".h5")
            sign[device_inx - 1] = 1

def check_device():
    global sign, SERVER_HOST
    while(True):
        k = 0
        for i in range(len(sign)):
            if (sign[i] == 1):
                k = k + 1
            else:
                break
        if (k == len(sign)):
            sending(SERVER_HOST,2222)
            for j in range(len(sign)):
                sign[j] = 0

def sending(host,port):
        BUFFER_SIZE = 8192
        SEPARATOR = "<SEPARATOR>"
        c = socket.socket()
        while(True):
            try:
                c.connect((host, port))
                break
            except:
                print("------------Refuse-------------")
                
        filename = "model/global_model1.h5"
        filesize = os.path.getsize(filename)
        try:
            c.send(f"{filename}{SEPARATOR}{filesize}".encode())
        except:
            pass
        progress = tqdm.tqdm(range(filesize), f"Sending {filename}", unit="B", unit_scale=True, unit_divisor=1024)
        with open(filename, "rb") as f:
            for _ in progress:
                bytes_read = f.read(BUFFER_SIZE)
                if not bytes_read:
                    break
                try:
                    c.sendall(bytes_read)
                except:
                    pass
                progress.update(len(bytes_read))
        c.close()

def receiving():
    global EDGE_HOST
    SERVER_PORT = 3333
    s = socket.socket()
    s.bind((EDGE_HOST, SERVER_PORT))
    while(True):
            BUFFER_SIZE = 8192
            SEPARATOR = "<SEPARATOR>"
            s.listen(1)
            client_socket, address = s.accept() 
            try:
                received = client_socket.recv(BUFFER_SIZE).decode()
            except:
                received = "global_model1.h5<SEPARATOR>99144"
            filename, filesize = received.split(SEPARATOR)
            filename = os.path.basename(filename)
            filesize = int(filesize)
            progress = tqdm.tqdm(range(filesize), f"Receiving {filename}", unit="B", unit_scale=True, unit_divisor=1024)
            with open(filename, "wb") as f:
                for _ in progress:
                    bytes_read = client_socket.recv(BUFFER_SIZE)
                    if not bytes_read:    
                        break
                    f.write(bytes_read)
                    progress.update(len(bytes_read))
            client_socket.close()
            for i in range(2): #for 2 devices
                shutil.copy2("model/global_model1.h5","device"+str(i+1)+"/global_model1.h5")
            #sending(Rpi_ip,5555)
            print("The global model from the server is sent to the devices...")

def receiving_from_devices():
    global EDGE_HOST
    SERVER_PORT = 4444
    s = socket.socket()
    s.bind((EDGE_HOST, SERVER_PORT))
    while(True):
            BUFFER_SIZE = 4096
            SEPARATOR = "<SEPARATOR>"
            s.listen(1)
            client_socket, address = s.accept() 
            filename = "device_3.h5"
            try:
                received = client_socket.recv(BUFFER_SIZE).decode()
                print(received)
            except:
                received = "device_3.h5<SEPARATOR>99144"
            filename, filesize = received.split(SEPARATOR)
            filename = os.path.basename(filename)
            filesize = int(filesize)
            progress = tqdm.tqdm(range(filesize), f"Receiving {filename}", unit="B", unit_scale=True, unit_divisor=1024)
            with open(filename, "wb") as f:
                for _ in progress:
                    bytes_read = client_socket.recv(BUFFER_SIZE)
                    if not bytes_read:    
                        break
                    f.write(bytes_read)
                    progress.update(len(bytes_read))
            client_socket.close()
            shutil.copy2("device_3.h5","deviceModels/device_"+str(i+1)+".h5")
            print("Local models received from real a devices...")

T = list()
for i in range(number_of_devices):
    T.append(Thread(target=device_layer, args=('device_' + str(i+1)+ '.h5', i+1)))
for i in range(number_of_devices):
    T[i].start()
r1 = Thread(target=check_device)
r2 = Thread(target=receiving)
r3 = Thread(target=receiving_from_devices)
r1.start()
r2.start()
r3.start()