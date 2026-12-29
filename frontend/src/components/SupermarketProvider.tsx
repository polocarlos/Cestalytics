import { type ReactNode, useState } from 'react'
import { useSupermarkets } from '../api/queries'
import { SupermarketContext } from '../supermarket'

export function SupermarketProvider({ children }: { children: ReactNode }) {
  const [chosen, setChain] = useState('')
  const { data: supermarkets = [] } = useSupermarkets()
  const present = supermarkets.filter(({ receipt_count }) => receipt_count > 0)
  // Si se borran los tickets del elegido, se vuelven a ver todos.
  const chain = present.length > 1 && present.some(({ key }) => key === chosen) ? chosen : ''

  return <SupermarketContext value={{ chain, setChain, present }}>{children}</SupermarketContext>
}
