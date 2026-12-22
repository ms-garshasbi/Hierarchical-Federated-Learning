import os, tqdm, socket, time, json, requests,shutil
import numpy as np
import pandas as pd
from numpy import loadtxt
from numpy import array
from tensorflow.keras.models import load_model

def split_sequence(n_steps):
    req = requests.get('http://localhost:48080/api/v1/event/count')
    lenOfAllData = req.json()
    req = requests.get('http://localhost:48080/api/v1/event/device/Vibration_Table_Device_Service/'+str(lenOfAllData))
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
    dataset = pd.read_csv('vibTable.csv')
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

start = time.time()
k = 0
while (True):  
    if (os.path.isfile("global_model1.h5") == True):
        k = k +1
        end = time.time()
        waiting_time = end - start
        save_waiting_time(waiting_time)
        time.sleep(4)
        print("New round: Device 1 is training...")
        n_steps = 10    
        X, y = split_sequence2(n_steps)
        n_features = 1
        X = X.reshape((X.shape[0], X.shape[1], n_features))
        #model = load_model("model/global_model1.h5")
        model = load_model("model/device_2.h5")

        model.fit(X, y, epochs=10, verbose=0)
        
        
        model.save("device_2.h5")
        model.save("model/device_2.h5")
        model.save("model/r/device"+str(k)+".h5")
        
        communication_cost_upload("device_2.h5")
        communication_cost_download("global_model1.h5")
        shutil.copy2("device_2.h5", "../deviceModels")
        try:
            os.remove("global_model1.h5")
        except:
            pass
        try:
            os.remove("device_2.h5")
        except:
            pass
        print("Device 1 finished training...")
        start = time.time()