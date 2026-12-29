import type { Period } from '../api/types'
import { SupermarketFilter } from './SupermarketFilter'
import { getToday, isPublicDemo } from '../publicDemo'
import { getPresetPeriod, type PeriodPreset, usePeriod } from '../period'

const PRESETS: { value: PeriodPreset; label: string }[] = [
  { value: 'all', label: 'Todo' },
  { value: 'last-3', label: 'Últimos 3 meses' },
  { value: 'last-12', label: 'Últimos 12 meses' },
  { value: 'this-year', label: 'Este año' },
  { value: 'custom', label: 'Entre dos fechas' },
]

// La demo pública solo tiene calculados los periodos fijos.
const AVAILABLE_PRESETS = PRESETS.filter(({ value }) => !isPublicDemo || value !== 'custom')

export function PeriodFilter() {
  const { selection, setSelection } = usePeriod()
  const { preset, period } = selection

  const choosePreset = (value: PeriodPreset) => {
    // Al pasar a fechas libres se parte de las que ya había.
    const newPeriod = value === 'custom' ? period : getPresetPeriod(value, getToday())
    setSelection({ preset: value, period: newPeriod })
  }
  const changeDates = (changes: Partial<Period>) => {
    setSelection({ preset: 'custom', period: { ...period, ...changes } })
  }

  return (
    <div className="filters">
      <label>
        Periodo
        <select
          value={preset}
          onChange={(event) => choosePreset(event.target.value as PeriodPreset)}
        >
          {AVAILABLE_PRESETS.map(({ value, label }) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
      {preset === 'custom' && (
        <>
          <label>
            Desde
            <input
              type="date"
              value={period.start ?? ''}
              max={period.end ?? undefined}
              onChange={(event) => changeDates({ start: event.target.value || null })}
            />
          </label>
          <label>
            Hasta
            <input
              type="date"
              value={period.end ?? ''}
              min={period.start ?? undefined}
              onChange={(event) => changeDates({ end: event.target.value || null })}
            />
          </label>
        </>
      )}
      <SupermarketFilter />
    </div>
  )
}
