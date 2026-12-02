import { useId, useState } from 'react'
import type { Building } from '../types/api'

interface Props {
  label: string
  placeholder: string
  buildings: Building[]
  selected: Building | null
  onSelect: (building: Building | null) => void
  onFocus: () => void
}

export default function LocationPicker({ label, placeholder, buildings, selected, onSelect, onFocus }: Props) {
  const inputId = useId()
  const listId = useId()
  const [query, setQuery] = useState('')
  const [open, setOpen] = useState(false)
  const [activeIndex, setActiveIndex] = useState(0)
  const display = selected ? selected.name : query
  const needle = query.trim().toLocaleLowerCase()
  const options = buildings.filter((building) =>
    !needle || [building.name, building.abbreviation ?? '', ...building.aliases]
      .some((value) => value.toLocaleLowerCase().includes(needle)),
  )

  function choose(building: Building) {
    onSelect(building)
    setQuery('')
    setOpen(false)
  }

  return (
    <div className="relative">
      <label htmlFor={inputId} className="mb-2 block text-sm font-semibold text-slate-800">{label}</label>
      <input
        id={inputId}
        type="text"
        role="combobox"
        aria-autocomplete="list"
        aria-controls={listId}
        aria-expanded={open}
        aria-activedescendant={open && options.length > 0 ? `${listId}-option-${activeIndex}` : undefined}
        value={display}
        placeholder={placeholder}
        autoComplete="off"
        onFocus={() => { onFocus(); setOpen(true) }}
        onBlur={() => window.setTimeout(() => setOpen(false), 120)}
        onChange={(event) => { onSelect(null); setQuery(event.target.value); setActiveIndex(0); setOpen(true) }}
        onKeyDown={(event) => {
          if (event.key === 'Escape') setOpen(false)
          if (event.key === 'ArrowDown' && options.length > 0) {
            event.preventDefault()
            setOpen(true)
            setActiveIndex((index) => (index + 1) % options.length)
          }
          if (event.key === 'ArrowUp' && options.length > 0) {
            event.preventDefault()
            setOpen(true)
            setActiveIndex((index) => (index - 1 + options.length) % options.length)
          }
          if (event.key === 'Enter' && open && options.length > 0) {
            event.preventDefault()
            choose(options[activeIndex])
          }
        }}
        className="w-full rounded-lg border border-slate-300 bg-white px-4 py-3 text-base outline-none placeholder:text-slate-400 focus:border-husky-blue focus:ring-2 focus:ring-husky-blue/20"
      />
      {open && (
        <div id={listId} role="listbox" className="absolute z-[1000] mt-1 max-h-60 w-full overflow-y-auto rounded-lg border border-slate-200 bg-white p-1 shadow-lg">
          {options.length === 0 ? <p className="px-3 py-3 text-sm text-slate-500">No matching buildings</p> : options.map((building, index) => (
            <button
              key={building.id}
              id={`${listId}-option-${index}`}
              type="button"
              role="option"
              aria-selected={selected?.id === building.id}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => choose(building)}
              className={`flex min-h-11 w-full items-center justify-between rounded-md px-3 py-2 text-left text-sm hover:bg-husky-paper focus:bg-husky-paper focus:outline-none ${index === activeIndex ? 'bg-husky-paper' : ''}`}
            >
              <span>{building.name}</span>
              {building.abbreviation && <span className="ml-2 text-xs text-slate-500">{building.abbreviation}</span>}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
