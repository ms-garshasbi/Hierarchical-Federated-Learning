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


def initilazation(number_of_devices):
    sign = list()
    number_of_aggregation = list()
    for i in range(number_of_devices):
        sign.append(0)
        number_of_aggregation.append(0)
    return sign, number_of_aggregation

sign, number_of_aggregation = initilazation(number_of_devices)

def device_layer(model_file_name, device_inx):
    global sign, number_of_aggregation
    while(True):
        time.sleep(3)
        if os.path.isfile("deviceModels/device_"+ str(device_inx) +".h5") == True:
            
            diff = 1
            number_of_aggregation[device_inx - 1] = number_of_aggregation[device_inx - 1] + 1
            if int(max(number_of_aggregation)) > number_of_aggregation[device_inx - 1]:
                diff = int(max(number_of_aggregation)) - number_of_aggregation[device_inx - 1] + 1
                number_of_aggregation[device_inx - 1] = max(number_of_aggregation)

            
            print("number_of_aggregation " + str(device_inx) + ": " + str(diff))
            
            print("Model of Device " + str(device_inx) + "was received and started the aggregation process at the edge level...")
            model_device = load_model("deviceModels/"+model_file_name)
            
            try:
                model_edge = load_model('global_model.h5')
            except:
                model_edge = load_model('model/global_model.h5')
            
            
            weights_device = model_device.get_weights()
            weights_edge = model_edge.get_weights()
            L = len(weights_device)
            global_edge_weights = weights_edge
            for x in range(L):
                global_edge_weights[x] = (diff*weights_device[x] + weights_edge[x])/(diff+1) 

            model_edge.set_weights(global_edge_weights)

            tr = 0
            while(tr == 0):
                try:
                    model_edge.save("global_model.h5")
                    tr = tr + 1
                except:
                    time.sleep(0.5)

            
            

            #Send aggregated edge model to devices
            if device_inx != 3:
            	shutil.copy2("global_model.h5","device"+str(device_inx)+"/global_model.h5")
            	#os.remove("deviceModels/device_"+ str(device_inx) +".h5")
            if device_inx == 3:
                sending(CONFIG["rpi"],5555)
                #os.remove("deviceModels/device_"+ str(device_inx) +".h5")
            sign[device_inx - 1] = 1



def check_device():
    global sign
    while(True):
        k = 0
        for i in range(len(sign)):
            if (sign[i] == 1):
                k = k + 1
            else:
                break
        if (k == len(sign)):
            sending(CONFIG["server"],2222)
            for j in range(len(sign)):
                sign[j] = 0



def sending(host,port):
    try:
        BUFFER_SIZE = 4096
        SEPARATOR = "<SEPARATOR>"
        c = socket.socket()
        print(f"[+] Connecting to {host}:{port}")
        tr = 0
        while(tr == 0):
            try:
                c.connect((host, port))
                tr = tr + 1
            except:
                print("------------Refuse-------------")
                time.sleep(1)
                #s.connect((host, port))
        print("[+] Connected.")
        print("Connected to the server to send the aggregated edge model...")

        filename = "global_model.h5"

        filesize = os.path.getsize(filename)

        try:
            c.send(f"{filename}{SEPARATOR}{filesize}".encode())
        except:
            pass


        progress = tqdm.tqdm(range(filesize), f"Sending {filename}", unit="B", unit_scale=True, unit_divisor=1024)
        with open(filename, "rb") as f:
            for _ in progress:
                # read the bytes from the file
                bytes_read = f.read(BUFFER_SIZE)
                if not bytes_read:
                    # file transmitting is done
                    break
                # we use sendall to assure transimission in 
                # busy networks
                try:
                    c.sendall(bytes_read)
                except:
                    pass
                # update the progress bar
                progress.update(len(bytes_read))
        # close the socket
        progress.close()
        c.close()
    except:
        pass


def receiving():
    SERVER_HOST = CONFIG["edge1"]
    SERVER_PORT = 3333
    s = socket.socket()
    s.bind((SERVER_HOST, SERVER_PORT))
    while(True):
            BUFFER_SIZE = 4096
            SEPARATOR = "<SEPARATOR>"

            s.listen(5)
            print(f"[*] Listening as {SERVER_HOST}:{SERVER_PORT}")

            client_socket, address = s.accept() 

            print(f"[+] {address} is connected.")

            try:
                received = client_socket.recv(BUFFER_SIZE).decode()
            except:
                received = "global_model.h5<SEPARATOR>73712"
            filename, filesize = received.split(SEPARATOR)
            filename = os.path.basename(filename)
            filesize = int(filesize)
            progress = tqdm.tqdm(range(filesize), f"Receiving {filename}", unit="B", unit_scale=True, unit_divisor=1024)
            with open(filename, "wb") as f:
                for _ in progress:
                    # read 1024 bytes from the socket (receive)
                    bytes_read = client_socket.recv(BUFFER_SIZE)
                    if not bytes_read:    
                        # nothing is received
                        # file transmitting is done
                        break
                    # write to the file the bytes we just received
                    f.write(bytes_read)
                    # update the progress bar
                    progress.update(len(bytes_read))

            client_socket.close()
            

            for i in range(2): #for 2 devices
                shutil.copy2("global_model.h5","device"+str(i+1)+"/global_model.h5")
            #sending(CONFIG["rpi"],5555)

            print("The global model was received from the server and sent to the devices...")



def receiving_from_devices():
    SERVER_HOST = CONFIG["edge1"]
    SERVER_PORT = 4444
    s = socket.socket()
    s.bind((SERVER_HOST, SERVER_PORT))
    while(True):
            BUFFER_SIZE = 4096
            SEPARATOR = "<SEPARATOR>"

            s.listen(5)
            print(f"[*] Listening as {SERVER_HOST}:{SERVER_PORT}")

            client_socket, address = s.accept() 

            print(f"[+] {address} is connected.")
            filename = "device_3.h5"
            try:
                received = client_socket.recv(BUFFER_SIZE).decode()
                print(received)
            except:
                received = "device_3.h5<SEPARATOR>73712"
            filename, filesize = received.split(SEPARATOR)
            filename = os.path.basename(filename)
            filesize = int(filesize)
            progress = tqdm.tqdm(range(filesize), f"Receiving {filename}", unit="B", unit_scale=True, unit_divisor=1024)
            with open(filename, "wb") as f:
                for _ in progress:
                    # read 1024 bytes from the socket (receive)
                    bytes_read = client_socket.recv(BUFFER_SIZE)
                    if not bytes_read:    
                        # nothing is received
                        # file transmitting is done
                        break
                    # write to the file the bytes we just received
                    f.write(bytes_read)
                    # update the progress bar
                    progress.update(len(bytes_read))

            client_socket.close()
            

            shutil.copy2("device_3.h5","deviceModels/device_"+str(i+1)+".h5")

            print("The global model was received from the server and sent to the devices...")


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