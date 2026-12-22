# Hierarchical Federated Learning

Code for the project on hierarchical federated learning (HFL) for industrial IoT. Several devices train a shared model to predict milling-machine vibration, without sending their raw sensor data anywhere. Only model weights are exchanged.

## How it works

The system has three layers:

1. **Devices** train a model on their own local vibration data. Some devices are simulated on a computer, and one is a real Raspberry Pi running EdgeX Foundry.
2. **Edge servers** collect the device models and combine them into one edge model. Devices don't have to finish at the same time: a late model is still included, with a weight based on how far behind it is.
3. **The cloud server** collects the models from both edge servers and sends the combined global model back down.

This repeats round after round, so the model keeps improving without the data leaving the devices.

## Model

A small 1D convolutional neural network (CNN), built with TensorFlow/Keras. It takes the recent vibration readings and predicts the next one.

## Project structure

- `SERVER/`: the cloud server (`server.py`)
- `SHFL1/`, `SHFL2/`: the two edge servers (`edge_aggregation.py`)
  - `device1/`: simulated device using spindle vibration data (`vibSpindle.csv`)
  - `device2/`: simulated device using table vibration data (`vibTable.csv`)
- `Rpi/`: the real device on a Raspberry Pi
- `config.json`: IP addresses of all machines
- `model/` folders: saved Keras models (`.h5`)
- `results/` folders: measurements saved while the system runs

Each device folder also has a `Vib*Monitoring.py` script, which registers the device with EdgeX Foundry and streams its CSV data into it.

## Requirements

Install the Python packages:

```bash
pip install -r requirements.txt
```

The EdgeX parts also need a running EdgeX Foundry instance.

## Configuration

Set the IP address of each machine in `config.json`:

- `server`: the cloud server
- `edge1`, `edge2`: the two edge servers
- `rpi`: the Raspberry Pi
- `edgex`: the machine running EdgeX Foundry

The defaults (`127.0.0.1`) run everything on one machine. To use several machines, put each machine's IP address in the file and give every machine the same copy. If you copy only the `Rpi` folder to the Raspberry Pi, copy `config.json` into it as well.

## Running

Start each script in its own terminal, from inside its folder:

```bash
cd SERVER && python server.py
cd SHFL1 && python edge_aggregation.py
cd SHFL1/device1 && python vibSpindleAnalytics.py
cd SHFL1/device2 && python vibTableAnalytics.py
cd SHFL2 && python edge_aggregation.py
cd SHFL2/device1 && python vibSpindleAnalytics.py
cd SHFL2/device2 && python vibTableAnalytics.py
```

On the Raspberry Pi:

```bash
cd Rpi && python vibSpindleAnalytics.py
```

To stream the Raspberry Pi's data into EdgeX as well:

```bash
cd Rpi && python VibSpindleMonitoring.py
```

## Results

While the system runs, each component writes its measurements to text files in its `results` folder:

- `WT*.txt`: waiting time, in seconds, for each round
- `FC_upload*.txt` and `FC_download*.txt`: communication cost, the size in bytes of each model sent and received

## Data

`vibSpindle.csv` and `vibTable.csv` contain normalized vibration readings from a milling machine, one value per line. Each device has its own data file.
