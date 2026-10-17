# Grupo 16

## Luciano Varalli
## Joaquin Gimenez Ruiz
## Dafne Lucía Farfán
## Romina Alberdi
## Nicole Chavez

# Estructura del proyecto:

admin/
├── .env.example
├── .gitignore
├── README.md
├── main.py
├── poetry.lock
├── poetry.toml
├── pyproject.toml
├── requirements.txt
├── tests/
│   └── __init__.py
└── src/
    ├── core/
    │   ├── __init__.py
    │   ├── bcrypt.py
    │   ├── database.py
    │   ├── models/                         
    │   │   ├── ajuste.py
    │   │   ├── cupo.py
    │   │   ├── detalle_entrega.py
    │   │   ├── detalle_pedido.py
    │   │   ├── entrega.py
    │   │   ├── enums.py
    │   │   ├── pedido.py
    │   │   ├── permiso.py
    │   │   ├── personal.py
    │   │   ├── rol.py
    │   │   ├── rol_permiso.py
    │   │   ├── sectores.py
    │   │   ├── tipo_menu.py
    │   │   ├── tipo_personal.py
    │   │   └── usuarios.py
    │   ├── Repository/                      
    │   │   ├── __init__.py
    │   │   ├── ajuste_repository.py
    │   │   ├── cupo_repository.py
    │   │   ├── detalle_entrega_repository.py
    │   │   ├── detalle_pedido_repository.py
    │   │   ├── entrega_repository.py
    │   │   ├── menu_repository.py
    │   │   ├── pedido_repository.py
    │   │   ├── permisos_repository.py
    │   │   ├── personal_repository.py
    │   │   ├── rol_permiso_repository.py
    │   │   ├── roles_repository.py
    │   │   ├── sectores_repository.py
    │   │   ├── tipos_personal_repository.py
    │   │   └── usuarios_repository.py
    │   ├── services/                        
    │   │   ├── ajuste_service.py
    │   │   ├── autorizacion_service.py
    │   │   ├── cupo_service.py
    │   │   ├── cupo_validaciones.py
    │   │   ├── entrega_service.py
    │   │   ├── login_service.py
    │   │   ├── pedido_service.py
    │   │   ├── permisos_service.py
    │   │   ├── personal_service.py
    │   │   ├── resumen_service.py
    │   │   ├── sectores_service.py
    │   │   ├── session_service.py
    │   │   ├── tipo_menu_service.py
    │   │   └── usuario_service.py
    │   └── Seeds/                           
    │       ├── __init__.py
    │       ├── ajuste_seeds.py
    │       ├── cupo_seeds.py
    │       ├── detalle_entrega_seeds.py
    │       ├── detalle_pedido_seeds.py
    │       ├── entrega_seeds.py
    │       ├── menu_seeds.py
    │       ├── pedido_seeds.py
    │       ├── permisos_seeds.py
    │       ├── personal_seeds.py
    │       ├── rol_permiso_seeds.py
    │       ├── roles_seeds.py
    │       ├── sectores_seeds.py
    │       ├── tipos_personal_seeds.py
    │       └── usuarios_seeds.py
    └── web/
        ├── __init__.py
        ├── config.py
        ├── controllers/
        │   ├── admin.py
        │   ├── auth.py
        │   ├── personal.py
        │   ├── sectores.py
        │   └── tipos_menu.py
        ├── handlers/
        │   ├── error.py
        │   ├── swagger_api.py
        │   └── api/
        │       ├── __init__.py
        │       ├── autenticacion_api.py
        │       ├── autorizaciones_api.py
        │       ├── comidas_autorizadas_api.py
        │       ├── cupos_api.py
        │       ├── entregas_api.py
        │       ├── general_api.py
        │       ├── pedidos_api.py
        │       ├── personal_api.py
        │       ├── resumenes_api.py
        │       ├── sectores_api.py
        │       └── usuarios_api.py
        ├── middleware/
        │   └── mantenimiento.py
        ├── static/
        │   └── styles.css
        └── templates/
            ├── about.html
            ├── error.html
            ├── home.html
            ├── layout.html
            ├── mantenimiento.html
            ├── admin/
            │   ├── ajustes.html
            │   ├── cupos.html
            │   ├── dashboard.html
            │   ├── form_cupo.html
            │   ├── form_sector.html
            │   ├── form_tipo_menu.html
            │   ├── form_usuario.html
            │   ├── perfil.html
            │   ├── sectores.html
            │   ├── tipos_menu.html
            │   └── usuarios.html
            ├── auth/
            │   └── login.html
            └── personal/
                ├── form.html
                └── index.html