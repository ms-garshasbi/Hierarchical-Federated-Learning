import os, tqdm, socket, time, json, requests, shutil
import numpy as np
import pandas as pd
from numpy import loadtxt
from numpy import array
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

def sending(host,port):
    #try:
        BUFFER_SIZE = 8192
        SEPARATOR = "<SEPARATOR>"
        c = socket.socket()
        print(f"[+] Connecting to {host}:{port}")
        c.connect((host, port))
        #s.connect((host, port))
        print("[+] Connected.")
        print("Connected to the server to send the aggregated edge model...")

        filename = "device_3.h5"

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
    #except:
        #pass


def receiving():
    SERVER_HOST = CONFIG["rpi"]  # address this device listens on
    SERVER_PORT = 5555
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
                received = "global_model2.h5<SEPARATOR>73712"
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

            print("The global model was received from the server...")






def split_sequence(n_steps):
    req = requests.get('http://localhost:48080/api/v1/event/count')
    lenOfAllData = req.json()
    req = requests.get('http://localhost:48080/api/v1/event/device/Vibration_Spindle_Device_Service/'+str(lenOfAllData))
    data = req.json()
    i = len(data) - 1
    l_data = list()
    while (i >= 0):
        l_data.append(float(data[i]['readings'][0]['value']))
        i = i - 1    
    X, y = list(), list()
    for i in range(len(data)):
        end_ix = i + n_steps
        if end_ix > len(data)-1:
            break
        seq_x, seq_y = l_data[i:end_ix], l_data[end_ix]
        X.append(seq_x)
        y.append(seq_y)
    return array(X), array(y)


def split_sequence2(n_steps):
    dataset = pd.read_csv('vibSpindle.csv')
    ds = dataset.values
    sequence = ds
    X, y = list(), list()
    for i in range(len(sequence)):
        end_ix = i + n_steps
        if end_ix > len(sequence)-1:
            break
        seq_x, seq_y = sequence[i:end_ix], sequence[end_ix]
        X.append(seq_x)
        y.append(seq_y)
    return array(X), array(y)


def save_waiting_time(content):
    f = open("results/WT.txt", "a")
    f.write(str(content)+"\n")
    f.close()

def communication_cost_upload(file):
    size = os.path.getsize("model/"+file) 
    f = open("results/FC_upload.txt", "a")
    f.write(str(size)+"\n")
    f.close()
def communication_cost_download(file):
    size = os.path.getsize("model/"+file) 
    f = open("results/FC_download.txt", "a")
    f.write(str(size)+"\n")
    f.close()

T = Thread(target=receiving)
T.start()

start = time.time()
k = 0
while (True):  

    if (os.path.isfile("global_model2.h5") == True):
        k = k + 1
        end = time.time()
        waiting_time = end - start
        save_waiting_time(waiting_time)

        print("New round: Device 1 is training...")
        n_steps = 10    
        
        X, y = split_sequence2(n_steps)
        n_features = 1
        X = X.reshape((X.shape[0], X.shape[1], n_features))
        
        model = load_model("model/device_3.h5")
        
        # while(True):
        #     try:
        #         model = load_model("global_model2.h5")
        #         break
        #     except:
        #         model = load_model("model/global_model2.h5")
        #         break
        
        model.fit(X, y, epochs=10, verbose=0)
        model.save("device_3.h5")
        model.save("model/device_3.h5")
        model.save("model/r/device"+str(k)+".h5")
        communication_cost_upload("device_3.h5")
        communication_cost_download("global_model2.h5")
        sending(CONFIG["edge2"],7777)
        os.remove("global_model2.h5")
        os.remove("device_3.h5")
        print("Device 1 finished training...")
        start = time.time()