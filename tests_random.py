def printer_factory(input: int):
  calculation = 2*input
  def print_calculation():
    print(calculation)
  
  return print_calculation


if __name__ == "__main__":
  printer = printer_factory(2)
  printer()