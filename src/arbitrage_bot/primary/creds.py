import yaml


def load_creds(env:str = "remarkets"): # TODO: Translate to english.
  """Carga las credenciales en credenciales_primary.yml 

  Returns:
      dict: {"token": str, "refresh": str}
  """
  creds = None
  with open(f"./credenciales_{env}.yml", 'r') as f: # TODO: Maybe change to portability
    creds = yaml.safe_load(f) 
  return creds