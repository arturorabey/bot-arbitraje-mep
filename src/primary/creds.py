import yaml

def loadCreds(env:str = "remarkets"):
  """Carga las credenciales en credenciales_primary.yml

  Returns:
      dict: {"token": str, "refresh": str}
  """
  creds = None
  with open(f"./credenciales_{env}.yml", 'r') as f:
    creds = yaml.safe_load(f) 
  return creds