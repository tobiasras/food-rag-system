from fastapi import APIRouter, HTTPException, Query

from models.recipe import Recipe
from repository.GraphRepo import resolveIRI

router = APIRouter(prefix="/graph", tags=["graph"])


@router.get("/resolve")
async def resolve_iri(iri: str = Query(min_length=1)) -> Recipe:
    """Resolve a recipe IRI or return an appropriate HTTP error."""
    try:
        recipe = await resolveIRI(iri)
    except ValueError:
        raise HTTPException(status_code=400, detail="invalid IRI")
    if recipe is None:
        raise HTTPException(status_code=404, detail="recipe not found")
    return recipe
