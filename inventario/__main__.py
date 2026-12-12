import argparse
from .dominio import preparar

parser = argparse.ArgumentParser()
parser.add_argument("comando", choices=["preparar"])
parser.parse_args()
preparar()
print("Sessão de inventário preparada.")
