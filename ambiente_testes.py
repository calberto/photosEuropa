import os

# Os testes nunca leem o .env nem usam o Cloudinary.
os.environ["DOTENV_DISABLE"] = "1"
os.environ.setdefault("DEBUG", "True")
os.environ.pop("CLOUDINARY_URL", None)
os.environ["TESTES_RAPIDOS"] = "1"
