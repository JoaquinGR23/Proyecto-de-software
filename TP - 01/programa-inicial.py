from suma import suma
from resta import resta
from multiplicacion import multiplicacion
from division import division


def validar_numero(operador: str):  
    return operador.isnumeric()


primer_operando = input("Ingrese el primer operando: ")
print("Por favor, ingrese la operacion: ")
print(". Suma: +")
print(". Resta: -")
print(". Multiplicación: *")
print(". División: /")
operador = input("Ingrese la operacion: ")
segundo_operando = input("Ingrese el segundo operando: ")

if not validar_numero(primer_operando):
    print(". Primer operando invalido")
    exit(1)

if not validar_numero(segundo_operando):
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
    if segundo_operando != 0:
        resultado = division(primer_operando, segundo_operando)
    else:
        print("Error: No se puede dividir por cero.")
        exit(1)
else:
    print("Operador desconocido")
    exit(1)

print("El resultado de la operacion es: " + str(resultado))