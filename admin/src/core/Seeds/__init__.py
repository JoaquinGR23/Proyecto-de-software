import src.core.Seeds.roles_seeds as roles_seeds
import src.core.Seeds.sectores_seeds as sectores_seeds
import src.core.Seeds.usuarios_seeds as usuarios_seeds
import src.core.Seeds.menu_seeds as menu_seeds
import src.core.Seeds.permisos_seeds as permisos_seeds
import src.core.Seeds.personal_seeds as personal_seeds

def run():
    roles_seeds.run()
    sectores_seeds.run()
    usuarios_seeds.run()
    menu_seeds.run()
    permisos_seeds.run()
    personal_seeds.run()
