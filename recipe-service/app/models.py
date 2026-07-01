from sqlalchemy import Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Recipe(Base):
    __tablename__ = "recipes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    servings: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    # Ingredients and steps are stored as JSONB rather than separate tables.
    # A recipe's ingredient list is only ever read/written as a whole unit
    # (never queried by individual ingredient), so a normalized
    # ingredients/recipe_ingredients table pair would add joins with no
    # real benefit at this scale. JSONB keeps it queryable if we need that
    # later, unlike plain TEXT.
    ingredients: Mapped[list] = mapped_column(JSONB, nullable=False)
    # [{"name": "flour", "quantity": 2, "unit": "cup"}, ...]

    steps: Mapped[list] = mapped_column(JSONB, nullable=False)
    # ["Preheat oven to 350F", "Mix dry ingredients", ...]

    tags: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    # ["vegetarian", "dinner"]
