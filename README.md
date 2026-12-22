# SHFL: Hierarchical Federated Learning

Code for the project on hierarchical federated learning. Devices train a small CNN on machine vibration data. Edge servers combine the device models, and a cloud server combines the edge models.

## Folders

- `SERVER`: cloud server
- `SHFL1`, `SHFL2`: edge servers, each with two simulated devices
- `Rpi`: real device (Raspberry Pi)

## Setup

```bash
pip install -r requirements.txt
```

Set the IP address of each machine in `config.json`. The defaults (`127.0.0.1`) run everything on one machine.

## Run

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

Results (waiting time and communication cost) are saved in each `results` folder.
