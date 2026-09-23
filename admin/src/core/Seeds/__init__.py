import src.core.Seeds.roles_seeds as roles_seeds
import src.core.Seeds.sectores_seeds as sectores_seeds
import src.core.Seeds.usuarios_seeds as usuarios_seeds


def run():
    roles_seeds.run()
    sectores_seeds.run()
    usuarios_seeds.run()
