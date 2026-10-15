import src.core.Seeds.roles_seeds as roles_seeds
import src.core.Seeds.sectores_seeds as sectores_seeds
import src.core.Seeds.tipos_personal_seeds as tipos_personal_seeds
import src.core.Seeds.menu_seeds as menu_seeds
import src.core.Seeds.permisos_seeds as permisos_seeds
import src.core.Seeds.usuarios_seeds as usuarios_seeds
import src.core.Seeds.personal_seeds as personal_seeds
import src.core.Seeds.rol_permiso_seeds as rol_permiso_seeds
import src.core.Seeds.cupo_seeds as cupo_seeds
import src.core.Seeds.pedido_seeds as pedido_seeds
import src.core.Seeds.detalle_pedido_seeds as detalle_pedido_seeds
import src.core.Seeds.entrega_seeds as entrega_seeds
import src.core.Seeds.detalle_entrega_seeds as detalle_entrega_seeds
import src.core.Seeds.ajuste_seeds as ajuste_seeds

def run():
    """Ejecuta todos los seeds en el orden correcto para poblar la base de datos con datos iniciales."""
    roles_seeds.run()
    sectores_seeds.run()
    tipos_personal_seeds.run()
    menu_seeds.run()
    permisos_seeds.run()
    rol_permiso_seeds.run()
    usuarios_seeds.run()
    personal_seeds.run()
    cupo_seeds.run()
    pedido_seeds.run()
    # detalle_pedido_seeds.run() tira un error aqui
    entrega_seeds.run()
    detalle_entrega_seeds.run()
    ajuste_seeds.run()
