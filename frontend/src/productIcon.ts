export type IconName =
  | 'apple'
  | 'avocado'
  | 'bag'
  | 'berries'
  | 'bottle'
  | 'bread'
  | 'can'
  | 'cheese'
  | 'chocolate'
  | 'citrus'
  | 'cleaner'
  | 'coffee'
  | 'carrot'
  | 'eggs'
  | 'fish'
  | 'ham'
  | 'ice-cream'
  | 'jar'
  | 'leaves'
  | 'meat'
  | 'milk'
  | 'mushrooms'
  | 'oil'
  | 'packet'
  | 'banana'
  | 'melon'
  | 'pepper'
  | 'pizza'
  | 'produce'
  | 'roll'
  | 'sack'
  | 'tomato'
  | 'water'
  | 'yogurt'
  | 'zucchini'

/** Dibujo de cada categoría cuando el nombre no permite concretar más. */
const CATEGORY_ICONS: Record<string, IconName> = {
  fruit_vegetables: 'produce',
  meat: 'meat',
  fish: 'fish',
  milk_eggs: 'milk',
  yogurt_desserts: 'yogurt',
  deli: 'ham',
  bread: 'bread',
  pastries: 'packet',
  legumes_rice_pasta: 'packet',
  oil: 'oil',
  pantry: 'jar',
  breakfast: 'packet',
  preserves: 'jar',
  sweets_snacks: 'packet',
  nuts: 'packet',
  prepared: 'pizza',
  frozen: 'ice-cream',
  drinks: 'bottle',
  alcohol: 'bottle',
  water: 'water',
  hygiene: 'roll',
  personal_care: 'cleaner',
  cleaning_home: 'cleaner',
  other: 'bag',
}

/** Palabras que concretan el dibujo dentro de una categoría. */
const NAME_ICONS: { categoryKey: string; words: RegExp; icon: IconName }[] = [
  { categoryKey: 'fruit_vegetables', words: /\btomate/, icon: 'tomato' },
  { categoryKey: 'fruit_vegetables', words: /\b(manzana|pera)/, icon: 'apple' },
  { categoryKey: 'fruit_vegetables', words: /\b(patata|cebolla|ajo)/, icon: 'sack' },
  { categoryKey: 'fruit_vegetables', words: /\b(calabacin|pepino)/, icon: 'zucchini' },
  { categoryKey: 'fruit_vegetables', words: /\b(limon|naranja|mandarina|lima)/, icon: 'citrus' },
  { categoryKey: 'fruit_vegetables', words: /\b(champinon|seta)/, icon: 'mushrooms' },
  {
    categoryKey: 'fruit_vegetables',
    words: /\b(frambuesa|arandano|fresa|freson|mora|cereza|uva)/,
    icon: 'berries',
  },
  {
    categoryKey: 'fruit_vegetables',
    words: /\b(lechuga|brote|espinaca|canonigo|rucula|ensalada|cogollo)/,
    icon: 'leaves',
  },
  { categoryKey: 'fruit_vegetables', words: /\b(platano|banana)/, icon: 'banana' },
  { categoryKey: 'fruit_vegetables', words: /\baguacate/, icon: 'avocado' },
  { categoryKey: 'fruit_vegetables', words: /\bzanahoria/, icon: 'carrot' },
  { categoryKey: 'fruit_vegetables', words: /\bpimiento/, icon: 'pepper' },
  { categoryKey: 'fruit_vegetables', words: /\b(melon|sandia)/, icon: 'melon' },
  { categoryKey: 'prepared', words: /\b(gazpacho|salmorejo|caldo|sopa|crema)/, icon: 'milk' },
  {
    categoryKey: 'hygiene',
    words: /\b(champu|gel|jabon|acondicionador|desodorante|dentifrico|enjuague)/,
    icon: 'cleaner',
  },
  { categoryKey: 'milk_eggs', words: /\bhuevo/, icon: 'eggs' },
  { categoryKey: 'deli', words: /\b(queso|q\b|mozzarella|burrata|parmesano)/, icon: 'cheese' },
  { categoryKey: 'fish', words: /\b(atun|sardin|mejillon|berberecho|caballa)/, icon: 'can' },
  { categoryKey: 'breakfast', words: /\bcafe/, icon: 'coffee' },
  { categoryKey: 'sweets_snacks', words: /\b(chocolate|cacao)/, icon: 'chocolate' },
]

export function getProductIcon(categoryKey: string | null, productName = ''): IconName {
  if (categoryKey === null) return 'bag'
  const name = productName
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
  const match = NAME_ICONS.find((rule) => rule.categoryKey === categoryKey && rule.words.test(name))
  return match?.icon ?? CATEGORY_ICONS[categoryKey] ?? 'bag'
}
