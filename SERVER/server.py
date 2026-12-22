import socket
import tqdm
import os, time, json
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

e1 = False
e2 = False
SERVER_HOST = CONFIG["server"]  # address this server listens on
device1_ip = CONFIG["edge1"]    # edge server 1 (SHFL1)
device2_ip = CONFIG["edge2"]    # edge server 2 (SHFL2)

def save_waiting_time(content):
    f = open("results/WT.txt", "a")
    f.write(str(content)+"\n")
    f.close()

def communication_cost_upload(file,edge_id):
    size = os.path.getsize("model/"+file)
    f = open("results/FC_upload_"+str(edge_id)+".txt", "a")
    f.write(str(size)+"\n")
    f.close()

def communication_cost_download(file,edge_id):
    size = os.path.getsize("model/"+file)
    f = open("results/FC_download_"+str(edge_id)+".txt", "a")
    f.write(str(size)+"\n")
    f.close()

def aggregation():
    model_edge = load_model('model/global_edge.h5')
    model_global = load_model('model/global_model.h5')
    m_global = model_edge
    weights_edge = model_edge.get_weights()
    weights_global = model_global.get_weights()
    L = len(weights_edge)
    global_edge_weights = weights_edge
    for x in range(L):
        global_edge_weights[x] = (weights_edge[x] + weights_global[x])/2 #for 2 edge server
    m_global.set_weights(global_edge_weights)
    m_global.save("global_edge.h5")

def receive_device1():
    global e1, SERVER_HOST
    while(True):
        SERVER_PORT = 2222
        BUFFER_SIZE = 16384
        SEPARATOR = "<SEPARATOR>"
        s = socket.socket()
        s.bind((SERVER_HOST, SERVER_PORT))
        s.listen(1)
        client_socket, address = s.accept() 
        try:
            received = client_socket.recv(BUFFER_SIZE).decode()
        except:
            received = "global_edge1.h5<SEPARATOR>99144"
        filename="global_model1.h5"
        filesize = 99144
        filename = os.path.basename(filename)
        filesize = int(filesize)
        progress = tqdm.tqdm(range(filesize), f"Receiving {filename}", unit="B", unit_scale=True, unit_divisor=1024)
        with open(filename, "wb") as f:
            for _ in progress:
                bytes_read = client_socket.recv(BUFFER_SIZE)
                if not bytes_read:    
                    break
                f.write(bytes_read)
        client_socket.close()
        s.close()
        communication_cost_download("global_model1.h5",1)
        e1 = True
        print("Model received from edge server 1...")

def receive_device2():
    global e2, SERVER_HOST
    while(True):
        SERVER_PORT = 8888
        BUFFER_SIZE = 16384
        SEPARATOR = "<SEPARATOR>"
        s = socket.socket()
        s.bind((SERVER_HOST, SERVER_PORT))
        s.listen(1)
        client_socket, address = s.accept() 
        try:
            received = client_socket.recv(BUFFER_SIZE).decode()
        except:
            received = "global_edge2.h5<SEPARATOR>99144"
        filename="global_model2.h5"
        filesize = 73712
        filename = os.path.basename(filename)
        filesize = int(filesize)
        progress = tqdm.tqdm(range(filesize), f"Receiving {filename}", unit="B", unit_scale=True, unit_divisor=1024)
        with open(filename, "wb") as f:
            for _ in progress:
                bytes_read = client_socket.recv(BUFFER_SIZE)
                if not bytes_read:    
                    break
                f.write(bytes_read)
        client_socket.close()
        s.close()

        e2 = True
        print("Model received from edge server 2...")
        communication_cost_download("global_model2.h5",2)

def check_and_send():
    global e1,e2, device1_ip, device2_ip
    start = time.time()
    while(True):
        if (e1 == True and e2 == True):
            e1 = False
            e2 = False
            end = time.time()
            waiting_time = end - start
            save_waiting_time(waiting_time)
            print("Agreggation process is performing....")
            time.sleep(0.5)
            port = [3333,6666]
            BUFFER_SIZE = 8192
            SEPARATOR = "<SEPARATOR>"
            list_add = [device1_ip, device2_ip]
            for N in range(2): #Because we have two gateways
                s = socket.socket()
                s.connect((list_add[N], int(port[N])))
                filename = "model/global_model"+ str(N+1)+".h5"
                filesize = os.path.getsize(filename)
                s.send(f"{filename}{SEPARATOR}{filesize}".encode())
                progress = tqdm.tqdm(range(filesize), f"Sending {filename}", unit="B", unit_scale=True, unit_divisor=1024)
                with open(filename, "rb") as f:
                    for _ in progress:
                        bytes_read = f.read(BUFFER_SIZE)
                        if not bytes_read:
                            break
                        s.sendall(bytes_read)
                        progress.update(len(bytes_read))
                s.close()
                communication_cost_upload("global_model"+ str(N+1)+".h5",N+1)
            print("Send global model to all edge servers...")
            try:
                os.remove("global_model1.h5")
            except:
                pass
            try:
                os.remove("global_model2.h5")
            except:
                pass
            start = time.time()

t1 = Thread(target=receive_device1)
t2 = Thread(target=receive_device2)
t3 = Thread(target=check_and_send)
t1.start()
t2.start()
t3.start()