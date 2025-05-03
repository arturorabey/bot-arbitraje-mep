import sys
import requests as req
import yaml

# TODO: What does this program does? Is used? If yes, why exists src/arbitrage_bot/primary/creds.py and load_creds.py ?? Delete or merge the logic.

allowed_brokers = {
  "veta": "api.veta.xoms.com.ar",
  "remarkets": "api.remarkets.primary.com.ar",
}
allowed_brokers_list = list(allowed_brokers.keys())
def checkBroker(broker : str): # TODO: I asume broker is a str. check.  
  if broker not in allowed_brokers_list:
    print(f"{broker} no es un broker válido, se puede usar uno de los siguientes:")
    for b in allowed_brokers_list:
      print(b)
    sys.exit()

print("Ingresar broker: ")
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

with open(f"credenciales_{broker}.yml", "w+") as f:
  yaml.dump({"token":token}, f)