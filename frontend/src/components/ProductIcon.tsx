import type { ReactNode } from 'react'
import { getAisle, getAisleStyle } from '../aisles'
import { getProductIcon, type IconName } from '../productIcon'

/*
 * Dibujos propios, apoyados en la base de un lienzo de 80 × 100. El color
 * principal es el del pasillo; «body», «dark» y los demás están en components.css.
 */
const DRAWINGS: Record<IconName, ReactNode> = {
  apple: (
    <>
      <path d="M40 40c-24-10-34 10-31 30 3 18 15 30 31 28 16 2 28-10 31-28 3-20-7-40-31-30z" />
      <path d="M40 41c0-10 4-17 12-22" className="icon-dark-line" />
      <path d="M50 24c6-9 14-10 20-8-2 8-10 13-20 8z" />
      <path d="M20 58c-2 12 3 24 10 29" className="icon-shine" />
    </>
  ),
  bag: (
    <>
      <path d="M12 46h56l4 54H8z" />
      <path d="M27 58V42c0-18 26-18 26 0v16" className="icon-dark-line" />
    </>
  ),
  berries: (
    <>
      <g className="icon-red">
        <circle cx="20" cy="62" r="11" />
        <circle cx="40" cy="56" r="12" />
        <circle cx="60" cy="62" r="11" />
      </g>
      <path d="M5 66h70l-6 34H11z" className="icon-body" />
      <path d="M22 76h36v14H22z" />
    </>
  ),
  bottle: (
    <>
      <path d="M32 10h16v18c10 8 14 14 14 24v48H18V52c0-10 4-16 14-24z" />
      <path d="M31 4h18v10H31z" className="icon-dark" />
      <path d="M18 56h44v22H18z" className="icon-paper" />
      <path d="M26 67h28" className="icon-line" />
    </>
  ),
  bread: (
    <>
      <path d="M8 100V62C-4 44 12 32 40 32s44 12 32 30v38z" />
      <path d="M16 93V58c-7-11 4-18 24-18s31 7 24 18v35z" className="icon-crumb" />
    </>
  ),
  can: (
    <>
      <path d="M8 58h64v36c0 8-64 8-64 0z" className="icon-body" />
      <path d="M8 68h64v20H8z" />
      <ellipse cx="40" cy="58" rx="32" ry="9" className="icon-paper" />
      <ellipse cx="40" cy="58" rx="24" ry="5.500" className="icon-body" />
    </>
  ),
  cheese: (
    <>
      <path d="M5 76l56-34c10 6 14 20 14 34z" />
      <path d="M5 76h70v24H5z" className="icon-yellow" />
      <circle cx="25" cy="89" r="5" />
      <circle cx="51" cy="86" r="4" />
    </>
  ),
  chocolate: (
    <>
      <path d="M16 28h48v72H16z" />
      <path d="M16 28h48v26H16z" className="icon-body" />
      <path d="M22 34h11v14H22zM35 34h11v14H35zM48 34h11v14H48z" />
      <path d="M24 68h32M24 78h20" className="icon-paper-line" />
    </>
  ),
  citrus: (
    <>
      <g className="icon-yellow">
        <ellipse cx="25" cy="80" rx="22" ry="19" />
        <ellipse cx="56" cy="80" rx="22" ry="19" />
        <ellipse cx="40" cy="55" rx="22" ry="19" />
      </g>
      <path d="M40 38c2-12 12-18 24-16-2 12-12 19-24 16z" />
      <path d="M26 52c2-5 6-7 10-8" className="icon-shine" />
    </>
  ),
  cleaner: (
    <>
      <path d="M20 42h40l6 14v44H14V56z" />
      <path d="M32 28h16v14H32z" className="icon-body" />
      <path d="M29 16h22v14H29z" className="icon-dark" />
      <path d="M22 62h36v24H22z" className="icon-paper" />
    </>
  ),
  coffee: (
    <>
      <path d="M14 34h52v66H14z" />
      <path d="M14 34l6-12h40l6 12z" className="icon-dark" />
      <path d="M25 58h25v14a10 10 0 0 1-10 10h-5a10 10 0 0 1-10-10z" className="icon-paper" />
      <path d="M50 62h7v9h-8" className="icon-paper-line" />
    </>
  ),
  crate: (
    <>
      <circle cx="22" cy="60" r="13" />
      <circle cx="58" cy="60" r="13" />
      <circle cx="40" cy="54" r="14" className="icon-red" />
      <path d="M4 64h72v36H4z" className="icon-wood" />
      <path d="M4 76h72M4 88h72" className="icon-paper-line" />
    </>
  ),
  eggs: (
    <>
      <g className="icon-egg">
        <ellipse cx="22" cy="66" rx="11" ry="15" />
        <ellipse cx="40" cy="66" rx="11" ry="15" />
        <ellipse cx="58" cy="66" rx="11" ry="15" />
      </g>
      <path d="M4 68h72l-6 32H10z" />
      <path d="M22 78h36v12H22z" className="icon-paper" />
    </>
  ),
  fish: (
    <>
      <path d="M4 80h72l-5 20H9z" className="icon-body" />
      <path d="M4 60c14-22 36-20 50-6l18-14c-3 12-3 26 0 38L54 66C40 84 18 82 4 60z" />
      <circle cx="18" cy="57" r="3" className="icon-paper" />
      <path d="M28 50c5 6 5 14 0 20" className="icon-paper-line" />
    </>
  ),
  ham: (
    <>
      <path d="M8 40h64v60H8z" className="icon-body" />
      <path d="M8 40h64v14H8z" />
      <ellipse cx="40" cy="77" rx="23" ry="15" className="icon-pink" />
      <path d="M24 75c8-6 22-7 32-1M27 83c8-4 18-4 26 0" className="icon-paper-line" />
    </>
  ),
  'ice-cream': (
    <>
      <path d="M14 52c0-17 12-26 26-26s26 9 26 26z" className="icon-body" />
      <path d="M12 56h56l-6 44H18z" />
      <path d="M8 49h64v9H8z" className="icon-dark" />
    </>
  ),
  jar: (
    <>
      <path d="M17 40h46v60H17z" />
      <path d="M14 30h52v12H14z" className="icon-dark" />
      <path d="M17 56h46v26H17z" className="icon-paper" />
      <circle cx="40" cy="69" r="8" />
    </>
  ),
  leaves: (
    <>
      <path d="M12 40l56 0 4 60H8z" className="icon-body" />
      <path d="M40 92C18 84 14 62 24 46c6 4 8 8 9 13 1-9 4-14 7-19 3 5 6 10 7 19 1-5 3-9 9-13 10 16 6 38-16 46z" />
      <path d="M12 34h56v10H12z" className="icon-dark" />
      <path d="M40 60v26" className="icon-paper-line" />
    </>
  ),
  meat: (
    <>
      <path d="M12 68c-4-24 14-34 30-30 18-4 30 10 26 30z" />
      <circle cx="52" cy="54" r="6" className="icon-paper" />
      <path d="M21 58c3-7 9-10 16-10" className="icon-shine" />
      <path d="M5 66h70l-5 34H10z" className="icon-body" />
      <path d="M22 76h36v14H22z" />
    </>
  ),
  milk: (
    <>
      <path d="M16 46l10-20h28l10 20v54H16z" className="icon-body" />
      <path d="M16 60h48v24H16z" />
      <path d="M26 16h28v11H26z" />
      <path d="M26 72h28" className="icon-paper-line" />
    </>
  ),
  mushrooms: (
    <>
      <path d="M17 52h12v18H17zM50 52h12v18H50z" className="icon-paper" />
      <path d="M5 56c0-22 36-22 36 0zM39 56c0-22 36-22 36 0z" className="icon-egg" />
      <path d="M5 66h70l-6 34H11z" className="icon-body" />
      <path d="M22 76h36v14H22z" />
    </>
  ),
  oil: (
    <>
      <path d="M32 14h16v20c14 8 16 16 16 26v40H16V60c0-10 2-18 16-26z" />
      <path d="M30 6h20v12H30z" className="icon-dark" />
      <path d="M16 62h48v26H16z" className="icon-paper" />
      <path d="M40 65c5 6 7 9 7 12a7 7 0 0 1-14 0c0-3 2-6 7-12z" />
    </>
  ),
  packet: (
    <>
      <path d="M12 34h56v66H12z" />
      <path d="M12 34l5-10h46l5 10z" className="icon-dark" />
      <path d="M22 52h36v32H22z" className="icon-paper" />
      <path d="M29 62h22M29 73h14" className="icon-line" />
    </>
  ),
  pizza: (
    <>
      <path d="M8 34h64v66H8z" className="icon-body" />
      <path d="M8 86h64v14H8z" />
      <circle cx="40" cy="60" r="20" className="icon-yellow" />
      <circle cx="33" cy="54" r="4.500" />
      <circle cx="47" cy="57" r="4.500" />
      <circle cx="38" cy="69" r="4.500" />
    </>
  ),
  roll: (
    <>
      <path d="M14 46h52v54H14z" className="icon-body" />
      <path d="M14 72h52v14H14z" />
      <ellipse cx="40" cy="46" rx="26" ry="13" className="icon-paper" />
      <ellipse cx="40" cy="46" rx="9" ry="4.500" />
    </>
  ),
  sack: (
    <>
      <path
        d="M24 34h32c14 16 18 30 16 48-1 12-8 18-16 18H24c-8 0-15-6-16-18-2-18 2-32 16-48z"
        className="icon-wood"
      />
      <path d="M28 34l-6-14h36l-6 14z" />
      <path d="M14 56l44 42M26 38l46 44M66 56L22 98M54 38L9 82" className="icon-net" />
      <path d="M22 62h36v20H22z" />
    </>
  ),
  tomato: (
    <>
      <path
        d="M40 50c-20-8-34 4-34 23 0 17 14 27 34 27s34-10 34-27c0-19-14-31-34-23z"
        className="icon-red"
      />
      <path d="M40 54l-17-6 11-4-5-10 11 6 11-6-5 10 11 4z" />
      <path d="M16 68c-1 8 2 14 7 18" className="icon-shine" />
    </>
  ),
  water: (
    <>
      <path d="M32 10h16v16c10 6 14 12 14 22v52H18V48c0-10 4-16 14-22z" className="icon-body" />
      <path d="M31 4h18v10H31zM18 56h44v20H18z" />
    </>
  ),
  yogurt: (
    <>
      <path d="M13 54h54l-7 46H20z" className="icon-body" />
      <path d="M8 44h64v11H8z" />
      <path d="M16 70h48l-2 16H18z" />
    </>
  ),
  zucchini: (
    <>
      <path d="M12 96C2 88 6 76 16 66l34-36c8-8 20-6 24 2s2 16-6 23L34 92c-8 7-16 9-22 4z" />
      <path d="M62 32l6-14 10 6-6 14z" className="icon-dark" />
      <path d="M20 82l38-40" className="icon-shine" />
    </>
  ),
}

interface ProductIconProps {
  categoryKey: string | null
  productName?: string
}

/** Dibujo decorativo: el nombre del producto siempre está escrito al lado. */
export function ProductIcon({ categoryKey, productName }: ProductIconProps) {
  return (
    <svg
      viewBox="0 0 80 100"
      className="product-icon"
      style={getAisleStyle(getAisle(categoryKey))}
      aria-hidden="true"
    >
      {DRAWINGS[getProductIcon(categoryKey, productName)]}
    </svg>
  )
}
