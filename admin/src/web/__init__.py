from flask import Flask
from flask  import render_template
from src.core import database
from src.web.config import config


def create_app(env="development", static_folder="../../static"):
    app = Flask(__name__, static_folder=static_folder)
    app.config.from_object(config[env])

    #Inicializo base de datos
    database.init_app(app)

    @app.route("/")
    def home():
        return render_template ('home.html')

    #Register commands
    @app.cli.command("reset-db")
    def reset_db():
        database.reset_db()
   
    @app.cli.command("seed-db")
    def seed_db():
        from src.core import Seeds
        print("Seeding database...")
        Seeds.run()
        print("✅ Database seeded!")
        
    return app