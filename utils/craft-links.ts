/** Reviewed exact CE class-to-recipe links. The map never imports the catalog.
 * Keep this deliberately narrow: inheritance or approximate classes are not recipes.
 * The catalogue and all shipped CE tables are checked by the accompanying tests.
 */
export function craftRecipeIdForClass(className: unknown): string | null {
  switch (className) {
    case 'CourierBag': return 'craftcourierbag'
    case 'ImprovisedBag': return 'craftimprovisedbag'
    default: return null
  }
}

export function craftRecipeHref(className: unknown): string | null {
  const id = craftRecipeIdForClass(className)
  return id === null ? null : '/craft?recipe=' + encodeURIComponent(id)
}
