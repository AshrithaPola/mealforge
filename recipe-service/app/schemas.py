from pydantic import BaseModel, ConfigDict


class Ingredient(BaseModel):
    name: str
    quantity: float
    unit: str


class RecipeCreate(BaseModel):
    title: str
    servings: int = 1
    ingredients: list[Ingredient]
    steps: list[str]
    tags: list[str] = []


class RecipeOut(RecipeCreate):
    # ConfigDict(from_attributes=True) lets this schema be built directly
    # from a SQLAlchemy Recipe object (recipe.title, recipe.id, ...)
    # instead of a dict — that's the "ORM mode" you'll see in older docs.
    model_config = ConfigDict(from_attributes=True)

    id: int
