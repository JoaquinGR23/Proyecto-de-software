
from suma import suma
from resta import resta
from multiplicacion import multiplicacion
from division import division
from validar_numero import operando_es_invalido
def validar_numero(operador: str):  # falta agregarlo en otro modulo
    return operador.isnumeric()


print("Por favor, ingrese la operacion: ")
print(". Suma: +")
print(". Resta: -")
print(". Multiplicación: *")
print(". División: /")
operador = input("Ingrese la operacion: ")
primer_operando = input("Ingrese el primer operando: ")
segundo_operando = input("Ingrese el segundo operando: ")

if operando_es_invalido(primer_operando):
    print(". Primer operando invalido")
    exit(1)

if operando_es_invalido(segundo_operando):
    print(". Segundo operando invalido")
    exit(1)

primer_operando = float(primer_operando)
segundo_operando = float(segundo_operando)

if operador == "+":
    resultado = suma(primer_operando, segundo_operando)
elif operador == "-":
    resultado = resta(primer_operando, segundo_operando)
elif operador == "*":
    resultado = multiplicacion(primer_operando, segundo_operando)
elif operador == "/":
    resultado = division(primer_operando, segundo_operando)
else:
    print("Operador desconocido ")
    exit(1)
print("El resultado de la operacion es: " + str(resultado))