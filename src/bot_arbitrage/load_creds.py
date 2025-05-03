import sys
import requests as req
import yaml

allowed_brokers = {
  "veta": "api.veta.xoms.com.ar",
  "remarkets": "api.remarkets.primary.com.ar",
}
allowed_brokers_list = list(allowed_brokers.keys())
def checkBroker(broker):
  if broker not in allowed_brokers_list:
    print(f"{broker} no es un broker válido, se puede usar uno de los siguientes:")
    for b in allowed_brokers_list:
      print(b)
    sys.exit()

print("ingresar broker: ")
broker = input()
checkBroker(broker)
print("Ingresar usuario: ")
username = input()
print("Ingresar contraseña: ")
password = input()

url = f"https://{allowed_brokers[broker]}/auth/getToken"
headers = {
  "X-Username": username,
  "X-Password": password
}

print(url)
res = req.post(url, headers=headers)
token = res.headers["X-Auth-Token"]

with open(f"credenciales_{broker}.yml", "w+") as f: # TODO: Change to importlib.resources (for portability)
  yaml.dump({"token":token}, f)