
from Suma import suma;
from Resta import resta;
from Multiplicacion import multiplicacion;
from Division import division;

def validar_operadores(operador: str):
    return operador.isnumeric();



primer_operando = input("Ingrese el primer operando: ")

print(". Suma: +");
print(". Resta: -");
print(". multiplicación: *");
print(". división: /");

operador=input("Ingrese un operador de los mencionados");

segundo_operando = input("Ingrese el segundo operando: ")

if not validar_operadores(primer_operando):
    print(". Primer operador incorrecto");
    exit(1);

if not validar_operadores(segundo_operando):
    print(". Segundo operador incorrecto");
    exit(1);

primer_operando = int(primer_operando);
segundo_operando = int(segundo_operando);

if(operador == "+"):
    suma(primer_operando, segundo_operando);
elif(operador == "-"):
    resta(primer_operando, segundo_operando);
elif(operador == "*"):
    multiplicacion(primer_operando, segundo_operando);
elif(operador == "/"):
    division(primer_operando, segundo_operando);
else:
    print("Se confundio de operador");