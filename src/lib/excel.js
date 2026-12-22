// Escribe un libro de Excel (.xlsx) en el navegador y lo descarga.
// Las hojas se comprimen por partes porque el detalle del tablero sin filtros tiene cerca de 300 mil filas.
//
// Una hoja es { nombre, columnas: [{ titulo, ancho, formato }], filas }, con filas como arreglos de valores.
// Los números van como números y lo demás como texto; null y undefined dejan la celda vacía.
import { strToU8, Zip, ZipDeflate } from 'fflate'

const CABECERA = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
const NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
const REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
const PAQ = 'http://schemas.openxmlformats.org/package/2006'
const TIPO = 'application/vnd.openxmlformats-officedocument.spreadsheetml'
const FILAS_POR_PARTE = 5000

// Posición de cada formato en cellXfs de styles.xml (0 es el normal y 1 el encabezado).
const ESTILOS = { entero: 2, decimal: 3 }
const ESTILOS_XML =
  `${CABECERA}<styleSheet xmlns="${NS}"><numFmts count="1"><numFmt numFmtId="164" formatCode="#,##0.0"/></numFmts>` +
  '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>' +
  '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>' +
  '<fill><patternFill patternType="solid"><fgColor rgb="FFEDEDEA"/><bgColor indexed="64"/></patternFill></fill></fills>' +
  '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>' +
  '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>' +
  '<cellXfs count="4"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>' +
  '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>' +
  '<xf numFmtId="3" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>' +
  '<xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/></cellXfs>' +
  '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'

const escapar = (t) =>
  String(t)
    // eslint-disable-next-line no-control-regex
    .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')

function letra(i) {
  let s = ''
  for (let n = i + 1; n > 0; n = Math.floor((n - 1) / 26)) s = String.fromCharCode(65 + ((n - 1) % 26)) + s
  return s
}

const pausa = () => new Promise((r) => setTimeout(r))

/** Arma el libro y devuelve un Blob. */
export async function crearLibro(hojas) {
  const partes = []
  let fallo = null
  const zip = new Zip((e, trozo) => (e ? (fallo = e) : partes.push(trozo)))
  const abrir = (ruta) => {
    const a = new ZipDeflate(ruta, { level: 6 })
    zip.add(a)
    return a
  }
  const agregar = (ruta, xml) => abrir(ruta).push(strToU8(xml), true)

  // Cada texto se guarda una sola vez y las celdas llevan su posición.
  const textos = new Map()
  const idTexto = (t) => {
    let i = textos.get(t)
    if (i == null) textos.set(t, (i = textos.size))
    return i
  }

  agregar(
    '[Content_Types].xml',
    `${CABECERA}<Types xmlns="${PAQ}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>` +
      `<Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="${TIPO}.sheet.main+xml"/>` +
      hojas.map((_, i) => `<Override PartName="/xl/worksheets/sheet${i + 1}.xml" ContentType="${TIPO}.worksheet+xml"/>`).join('') +
      `<Override PartName="/xl/styles.xml" ContentType="${TIPO}.styles+xml"/><Override PartName="/xl/sharedStrings.xml" ContentType="${TIPO}.sharedStrings+xml"/></Types>`,
  )
  agregar('_rels/.rels', `${CABECERA}<Relationships xmlns="${PAQ}/relationships"><Relationship Id="rId1" Type="${REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>`)
  agregar(
    'xl/workbook.xml',
    `${CABECERA}<workbook xmlns="${NS}" xmlns:r="${REL}"><sheets>` +
      hojas.map((h, i) => `<sheet name="${escapar(h.nombre)}" sheetId="${i + 1}" r:id="rId${i + 1}"/>`).join('') +
      '</sheets></workbook>',
  )
  agregar(
    'xl/_rels/workbook.xml.rels',
    `${CABECERA}<Relationships xmlns="${PAQ}/relationships">` +
      hojas.map((_, i) => `<Relationship Id="rId${i + 1}" Type="${REL}/worksheet" Target="worksheets/sheet${i + 1}.xml"/>`).join('') +
      `<Relationship Id="rId${hojas.length + 1}" Type="${REL}/styles" Target="styles.xml"/>` +
      `<Relationship Id="rId${hojas.length + 2}" Type="${REL}/sharedStrings" Target="sharedStrings.xml"/></Relationships>`,
  )
  agregar('xl/styles.xml', ESTILOS_XML)

  for (const [n, { columnas, filas }] of hojas.entries()) {
    const archivo = abrir(`xl/worksheets/sheet${n + 1}.xml`)
    const letras = columnas.map((_, i) => letra(i))
    const estilos = columnas.map((c) => (c.formato ? ` s="${ESTILOS[c.formato]}"` : ''))
    let xml =
      `${CABECERA}<worksheet xmlns="${NS}"><sheetViews><sheetView workbookViewId="0"${n === 0 ? ' tabSelected="1"' : ''}>` +
      '<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><cols>' +
      columnas.map((c, i) => `<col min="${i + 1}" max="${i + 1}" width="${c.ancho ?? 14}" customWidth="1"/>`).join('') +
      '</cols><sheetData><row r="1">' +
      columnas.map((c, i) => `<c r="${letras[i]}1" s="1" t="s"><v>${idTexto(c.titulo)}</v></c>`).join('') +
      '</row>'
    for (let i = 0; i < filas.length; i++) {
      const r = i + 2
      xml += `<row r="${r}">`
      filas[i].forEach((v, k) => {
        if (v == null || v === '' || Number.isNaN(v)) return
        xml += typeof v === 'number' ? `<c r="${letras[k]}${r}"${estilos[k]}><v>${v}</v></c>` : `<c r="${letras[k]}${r}" t="s"><v>${idTexto(String(v))}</v></c>`
      })
      xml += '</row>'
      if ((i + 1) % FILAS_POR_PARTE === 0) {
        archivo.push(strToU8(xml))
        xml = ''
        await pausa()
      }
    }
    xml += `</sheetData><autoFilter ref="A1:${letras.at(-1)}${filas.length + 1}"/></worksheet>`
    archivo.push(strToU8(xml), true)
  }

  agregar(
    'xl/sharedStrings.xml',
    `${CABECERA}<sst xmlns="${NS}" uniqueCount="${textos.size}">${[...textos.keys()].map((t) => `<si><t xml:space="preserve">${escapar(t)}</t></si>`).join('')}</sst>`,
  )
  zip.end()
  if (fallo) throw fallo
  return new Blob(partes, { type: `${TIPO}.sheet` })
}

export async function descargarLibro(nombre, hojas) {
  const url = URL.createObjectURL(await crearLibro(hojas))
  const a = document.createElement('a')
  a.href = url
  a.download = nombre
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 10000)
}
