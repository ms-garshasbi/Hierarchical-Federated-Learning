import requests, json, time, calendar, os
from requests_toolbelt.multipart.encoder import MultipartEncoder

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

IP = load_config()["edgex"]  # EdgeX Foundry host

# Make two calls to Core Metadata, to create the Addressable for the Device Service:
def createAddressables():
    # Create the addressable for the Device Service:
    url = 'http://' + IP + ':48081/api/v1/addressable'
    payload =   {
                    "name":         "VibSpindleMonitoring",
                    "protocol":     "HTTP",
                    "address":      IP,
                    "port":         49999,
                    "path":         "/VibSpindleMonitoring",
                    "publisher":    "none",
                    "user":         "none",
                    "password":     "none",
                    "topic":        "none"
                }
    headers = {'content-type': 'application/json'}
    response = requests.post(url, data=json.dumps(payload), headers=headers, verify=False)
    
def createValueDescriptors():
    url = 'http://' + IP +':48080/api/v1/valuedescriptor'
    payload =   {
                    "name":         "SpindleVibration",
                    "description":  "",
                    "type":         "float",
                    "uomLabel":     "count",
                    "defaultValue": "0",
                    "formatting":   "%s",
                    "labels":       [
                                    "vibSpindle",
                                    ]
                }
    headers = {'content-type': 'application/json'}
    response = requests.post(url, data=json.dumps(payload), headers=headers, verify=False)    

def uploadDeviceProfile():
    multipart_data = MultipartEncoder(
        fields={
                # a file upload field
                'file': ('file.py', open('EdgeXVibSpindleMonitoringProfile.yml', 'rb'), 'text/plain')
               }
        )

    url = 'http://'+ IP +':48081/api/v1/deviceprofile/uploadfile'
    response = requests.post(url, data=multipart_data,
                      headers={'Content-Type': multipart_data.content_type})

def createDeviceService():
    url = 'http://'+ IP +':48081/api/v1/deviceservice'
    payload =   {
                    "name":             "VibSpindleMonitoringDS",
                    "description":      "",
                    "labels":           [
                                        "vibration",
                                        ],
                    "adminState":       "unlocked",
                    "operatingState":   "enabled",
                    "addressable":  {
                        "name": "VibSpindleMonitoring"
                    }
                }
    headers = {'content-type': 'application/json'}
    response = requests.post(url, data=json.dumps(payload), headers=headers, verify=False)
    
def addNewDevice():
    url = 'http://'+ IP +':48081/api/v1/device'

    payload =   {
                        "name":             "VibSpindleMonitoringDevice",
                        "description":      "",
                        "adminState":       "unlocked",
                        "operatingState":   "enabled",
                        "protocols": {
                            "example": {
                            "host": IP,
                            "port": "1234",
                            "unitID": "1"
                            }
                        },
                        "addressable": {
                            "name": "VibSpindleMonitoring"
                        },
                        "labels": [
                            "vibration",
                            "acoustic"
                        ],
                        "location": "",
                        "service": {
                            "name": ""
                        },
                        "profile": {
                            "name": "EdgeXVibSpindleMonitoringProfile"
                        }
                    }

    headers = {'content-type': 'application/json'}
    response = requests.post(url, data=json.dumps(payload), headers=headers, verify=False)
    
#Read data from a dataset related to milling machin and send to core data
def NewEvent(val,device_service,sensor,timestamp):
    # Create the addressable for the Device Service:
    url = 'http://' + IP + ':48080/api/v1/event'
    payload =  {
                "origin":timestamp,
                "device":str(device_service),
                "readings":[{
                    "origin":timestamp,
                    "name":str(sensor),
                    "value":str(float(val))
                }]
            }
    headers = {'content-type': 'application/json'}
    response = requests.post(url, data=json.dumps(payload), headers=headers, verify=False)
    print("Result of create addressables: %s with message %s" % (response, response.text))


def vibSpindle():
    device_service = "Vibration_Spindle_Device_Service"
    sensor = "VibrationSpindle"
    val1 = f1.readline()
    ts = calendar.timegm(time.gmtime()) 
    NewEvent(val1,device_service,sensor,ts)

f1 = open("vibSpindle.csv", "r")

if __name__ == "__main__":

    createAddressables()
    createValueDescriptors()
    uploadDeviceProfile()
    createDeviceService()
    addNewDevice()

while True:
    vibSpindle()
    time.sleep(2)
