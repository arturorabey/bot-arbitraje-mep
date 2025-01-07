import numpy as np
import pandas as pd
def loadDF(path: str):
  """Carga un data frame con la info de Rava Bursátil

  Args:
      path (str): _description_

  Returns:
      _type_: _description_
  """
  df = pd.read_csv(path)
  df["Date"] = pd.to_datetime(df["fecha"])
  df["Price"] = df["cierre"]
  df_final = df[["Date","Price"]].copy()
  df_final.set_index("Date", inplace=True)
  return df_final

def loadPairs(ars_path: str, usd_path: str):
  ARS = loadDF(ars_path)
  USD = loadDF(usd_path)
  return ARS, USD

def getPrices(ARS: pd.DataFrame, USD: pd.DataFrame):
  ars_price = ARS[["Price"]]
  usd_price = USD[["Price"]]
  return ars_price, usd_price

def calculate_mep(ARS: pd.DataFrame, USD: pd.DataFrame):
  """Calcula el valor del dolar si compramos el bono en peso y lo vendemos en USD

  Args:
      ARS (pd.DataFrame): _description_
      USD (pd.DataFrame): _description_

  Returns:
      _type_: _description_
  """
  precios = ARS.merge(USD, how="inner", on="Date")
  precios.rename(columns={"Price_x": "Price_ARS", "Price_y": "Price_USD"}, inplace=True)
  precios["MEP"] = precios["Price_ARS"]/precios["Price_USD"]
  return precios[["MEP"]].copy()

def create_mep_df(ars: str, usd:str):
  ars_raw, usd_raw = loadPairs(ars, usd)
  ars, usd = getPrices(ars_raw, usd_raw)
  mep = calculate_mep(ars, usd)
  return mep

def simulate(df: pd.DataFrame, range: float):
  variaciones = 1 - np.random.uniform(0.0, np.abs(range), size=len(df))
  df["Ask"] = df["Price"]
  df["Bid"] = df["Ask"] * variaciones
  return df[["Bid","Ask"]].copy()