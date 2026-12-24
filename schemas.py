from pydantic import BaseModel, Field


class QuickAdd(BaseModel):
    text: str = Field(min_length=1, max_length=200)


class CategoryUpdate(BaseModel):
    category: str


class BudgetUpdate(BaseModel):
    monthly_limit: float = Field(ge=0)
