"""HTTP API wrapping the optimization model, so the frontend can request a meal plan.

Local-only for now, not deployed anywhere:
    uvicorn food_opt.api:app --reload --port 8000
"""

from __future__ import annotations

from uuid import UUID

import pyomo.environ as pyo
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator

from .data import count_excluded_ingredients, fetch_recipe_ingredients, fetch_recipes
from .model import InfeasiblePlanError, NutrientTarget, Weights, build_model, solve
from .shopping_list import build_shopping_list

app = FastAPI(title="Food Opt")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://food-opt.vercel.app"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


class NutrientTargetIn(BaseModel):
    minimum: float
    maximum: float

    @model_validator(mode="after")
    def _range_is_valid(self) -> "NutrientTargetIn":
        # Same rule as the DB's target_range_valid check. Without it an inverted range
        # reached Pyomo and blew up as a 500 while building the constraint.
        if self.minimum > self.maximum:
            raise ValueError(f"minimum ({self.minimum}) can't be greater than maximum ({self.maximum})")
        return self


class WeightsIn(BaseModel):
    cost: float
    variety: float
    prep_time: float


class PlanRequest(BaseModel):
    num_days: int = Field(gt=0, le=14)
    nutrient_targets: dict[str, NutrientTargetIn]
    weights: WeightsIn
    # Whose recipes to plan with: seed recipes + this user's own. Optional -- without
    # it only seed recipes are used. This scopes the catalog, it is NOT authentication
    # (the API has none; it's local-only, and recipes are readable by every signed-in
    # user through RLS anyway).
    user_id: UUID | None = None


class DayPlan(BaseModel):
    day: int
    servings: dict[str, int]


class ShoppingListItemOut(BaseModel):
    ingredient_name: str
    quantity_needed: float
    purchase_unit_label: str | None
    units_to_buy: int | None
    cost: float | None


class PlanResponse(BaseModel):
    status: str
    total_cost: float
    total_prep_time_minutes: float
    recipes_used: list[str]
    days: list[DayPlan]
    shopping_list: list[ShoppingListItemOut]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/plans", response_model=PlanResponse)
def create_plan(request: PlanRequest) -> PlanResponse:
    user_id = str(request.user_id) if request.user_id else None
    recipes = fetch_recipes(user_id)
    if not recipes:
        # Emptied by the user's own exclusions: a user-caused error, so 422 with a text
        # detail (a 500 goes out without CORS headers and the browser shows it as
        # "couldn't reach the backend"). Otherwise it's a server-side problem.
        excluded = count_excluded_ingredients(user_id)
        if excluded:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"No recipes left to plan with: every available recipe uses at least one of "
                    f"the {excluded} ingredient(s) you turned off."
                ),
            )
        raise HTTPException(status_code=500, detail="No recipes available")

    try:
        weights = Weights(
            cost=request.weights.cost, variety=request.weights.variety, prep_time=request.weights.prep_time
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    nutrient_targets = {
        key: NutrientTarget(minimum=t.minimum, maximum=t.maximum) for key, t in request.nutrient_targets.items()
    }

    # build_model() already solves the payoff-table sub-problems, so infeasible
    # targets surface there, before the final solve -- both must be covered.
    try:
        model = build_model(recipes, request.num_days, nutrient_targets, weights)
        result = solve(model)
    except InfeasiblePlanError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"No plan meets these nutrient targets with the available recipes ({exc}).",
        ) from exc

    status = str(result.solver.termination_condition)

    recipe_by_name = {r.name: r for r in recipes}
    days: list[DayPlan] = []
    total_cost = 0.0
    total_prep_time = 0.0
    total_servings: dict[str, int] = {}
    for d in model.DAYS:
        servings: dict[str, int] = {}
        for r in model.RECIPES:
            qty = round(pyo.value(model.x[r, d]))
            if qty > 0:
                servings[r] = qty
                total_servings[r] = total_servings.get(r, 0) + qty
                total_cost += recipe_by_name[r].cost * qty
                total_prep_time += recipe_by_name[r].prep_time_minutes * qty
        days.append(DayPlan(day=d, servings=servings))

    recipe_ingredients = fetch_recipe_ingredients([recipe_by_name[name] for name in total_servings])
    shopping_list = build_shopping_list(total_servings, recipe_ingredients)

    return PlanResponse(
        status=status,
        total_cost=round(total_cost, 2),
        total_prep_time_minutes=total_prep_time,
        recipes_used=sorted(total_servings),
        days=days,
        shopping_list=[
            ShoppingListItemOut(
                ingredient_name=item.ingredient_name,
                quantity_needed=round(item.quantity_needed, 1),
                purchase_unit_label=item.purchase_unit_label,
                units_to_buy=item.units_to_buy,
                cost=round(item.cost, 2) if item.cost is not None else None,
            )
            for item in shopping_list
        ],
    )
