from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import Recipe
from app.schemas import RecipeCreate, RecipeOut

# Creates the recipes table on startup if it doesn't exist yet. Fine for
# Phase 0 learning; a real project swaps this for versioned migrations
# (Alembic) once the schema needs to evolve without dropping data.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="recipe-service")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/recipes", response_model=RecipeOut, status_code=201)
def create_recipe(payload: RecipeCreate, db: Session = Depends(get_db)):
    recipe = Recipe(
        title=payload.title,
        servings=payload.servings,
        ingredients=[i.model_dump() for i in payload.ingredients],
        steps=payload.steps,
        tags=payload.tags,
    )
    db.add(recipe)
    db.commit()
    db.refresh(recipe)
    return recipe


@app.get("/recipes", response_model=list[RecipeOut])
def list_recipes(db: Session = Depends(get_db)):
    return db.query(Recipe).order_by(Recipe.id).all()


@app.get("/recipes/{recipe_id}", response_model=RecipeOut)
def get_recipe(recipe_id: int, db: Session = Depends(get_db)):
    recipe = db.get(Recipe, recipe_id)
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe


@app.put("/recipes/{recipe_id}", response_model=RecipeOut)
def update_recipe(recipe_id: int, payload: RecipeCreate, db: Session = Depends(get_db)):
    recipe = db.get(Recipe, recipe_id)
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    recipe.title = payload.title
    recipe.servings = payload.servings
    recipe.ingredients = [i.model_dump() for i in payload.ingredients]
    recipe.steps = payload.steps
    recipe.tags = payload.tags
    db.commit()
    db.refresh(recipe)
    return recipe


@app.delete("/recipes/{recipe_id}", status_code=204)
def delete_recipe(recipe_id: int, db: Session = Depends(get_db)):
    recipe = db.get(Recipe, recipe_id)
    if recipe is None:
        raise HTTPException(status_code=404, detail="Recipe not found")
    db.delete(recipe)
    db.commit()
