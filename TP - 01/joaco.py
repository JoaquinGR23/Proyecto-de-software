# crear carpeta
From Suma import suma;
From Resta import resta;
From Multiplicacion import multiplicacion;
From Divicion import divicion;

def validar_operadores(operador: str):
    return operador.isnumeric();



primer_operando = input("Ingrese el primer operando: ")

print(". Suma: +");
print(". Resta: -");
print(". multiplicación: *");
print(". división: /");

operador=input("Ingrese un operador de los mencionados");

segundo_operando = input("Ingrese el primer operando: ")

if not validar_operadores(primer_operando):
    exit(1);

if not validar_operadores(segundo_operando):
    exit(1);

if(operador == "+"):
    
elif(operador == "-"):
    
elif(operador == "*"):
    
elif(operador == "/"):
    
else
    print("Se confundio de operador");