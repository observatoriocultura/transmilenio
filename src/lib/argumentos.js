// Argumentos sobre colarse: un argumento principal por mensaje (redes/argumentos.py).
// Los ejemplos son paráfrasis de mensajes reales: el sitio no cita a cuentas particulares.
export const FAMILIAS = [
  { id: 'contra', nombre: 'Por qué está mal' },
  { id: 'hacer', nombre: 'Qué piden hacer' },
  { id: 'critica', nombre: 'Qué le critican al sistema' },
  { id: 'sin', nombre: 'Sin un argumento claro' },
]

export const ARGUMENTOS = [
  { id: 'robo', familia: 'contra', nombre: 'Es robar', que: 'Colarse es un robo, a la ciudad o a quien opera el sistema, y quien lo hace es un ladrón.', ejemplos: [
    { red: 'X', dia: '2026-12-02', texto: 'Sí le quita plata a Bogotá: a los operadores les pagan por kilómetro, y lo que falta lo pone el Distrito con impuestos.' },
    { red: 'X', dia: '2026-12-03', texto: 'El que es capaz de robarse un pasaje también roba en una tienda.' }] },
  { id: 'insulto', familia: 'contra', nombre: 'Solo insulta', que: 'Insultos a quien se cuela, sin otra razón. Algunos lo asocian con un grupo político o con una nacionalidad. No se muestran ejemplos.', ejemplos: [] },
  { id: 'pagar', familia: 'contra', nombre: 'Pague y ya', que: 'Quien paga no tiene problemas con los guardas, y la plata para el pasaje sí existe.', ejemplos: [
    { red: 'X', dia: '2026-11-10', texto: 'A mí, que siempre pago, ningún guarda me ha tratado mal.' },
    { red: 'X', dia: '2026-12-08', texto: 'Si le alcanza para las gafas, le alcanza para el pasaje.' }] },
  { id: 'cultura', familia: 'contra', nombre: 'Falta cultura', que: 'Colarse es una muestra más de la falta de cultura y del desorden en el sistema.', ejemplos: [
    { red: 'X', dia: '2026-12-06', texto: 'El problema no es el transporte sino la gente: en el metro de Medellín esto no se ve.' },
    { red: 'X', dia: '2026-12-05', texto: 'En la época de los buses de antes esto no pasaba.' }] },
  { id: 'injusto', familia: 'contra', nombre: 'Es injusto con quien paga', que: 'El que paga carga con las puertas, el desorden y el alza, mientras el colado entra gratis.', ejemplos: [
    { red: 'X', dia: '2026-12-05', texto: 'Los que pagamos sufrimos con las puertas nuevas y los colados pasan muertos de risa.' },
    { red: 'X', dia: '2026-12-07', texto: 'Con todo este desorden, que ni piensen en subir el pasaje en 2027.' }] },

  { id: 'golpes', familia: 'hacer', nombre: 'Que les peguen', que: 'Piden o celebran golpes, armas o incluso la muerte de quien se cuela. No se muestran ejemplos.', ejemplos: [] },
  { id: 'control', familia: 'hacer', nombre: 'Más control en las estaciones', que: 'Puertas y torniquetes que sirvan, más policía y guardas que sí vigilen.', ejemplos: [
    { red: 'X', dia: '2026-12-08', texto: 'Pongan puertas: con los pasajes que se recuperen se paga la inversión.' },
    { red: 'Instagram', dia: '2026-11-19', texto: 'Los guardas están pegados al celular y por las otras puertas se sigue metiendo la gente.' }] },
  { id: 'guardas', familia: 'hacer', nombre: 'Proteger a los guardas', que: 'Respaldan a los guardas, piden equiparlos para defenderse o reclaman por sus condiciones de trabajo.', ejemplos: [
    { red: 'X', dia: '2026-12-08', texto: 'No pueden exponerlos de esa forma: les faltan equipo, leyes que los respalden y compañía de la Policía.' },
    { red: 'X', dia: '2026-12-03', texto: 'Una trabajadora cuenta que les descuentan a ellos cuando la gente no paga.' }] },
  { id: 'castigo', familia: 'hacer', nombre: 'Multa o cárcel', que: 'Sanciones legales, económicas o sociales para quien se cuela.', ejemplos: [
    { red: 'X', dia: '2026-12-08', texto: 'Ya estuvo bien de pedagogía: que vengan las multas o el trabajo comunitario.' },
    { red: 'X', dia: '2026-12-03', texto: 'A quien trabaja y se cuela deberían quitarle el subsidio de transporte.' }] },

  { id: 'prioridades', familia: 'critica', nombre: 'Descuidan lo demás', que: 'Se vigila a los colados mientras siguen los robos, el acoso y las demoras.', ejemplos: [
    { red: 'Instagram', dia: '2026-11-12', texto: 'Roban con cuchillo en un vagón y los vigilantes están todos juntos en los otros.' },
    { red: 'X', dia: '2026-12-06', texto: 'La vigilancia cuida la plata del dueño, no a los pasajeros.' }] },
  { id: 'fuerza', familia: 'critica', nombre: 'Los guardas se exceden', que: 'Denuncian malos tratos en el control o dicen que un pasaje no justifica una agresión.', ejemplos: [
    { red: 'X', dia: '2026-12-08', texto: 'Colarse está mal y debe tener sanción, pero nadie tendría que salir golpeado por eso.' },
    { red: 'X', dia: '2026-12-01', texto: 'Lo acusaron de entrar sin pagar, mostró que sí había pagado y aun así llamaron a la Policía.' }] },
  { id: 'plata', familia: 'critica', nombre: 'La plata se va por otro lado', que: 'El negocio es de privados, o el hueco financiero no se tapa acabando con los colados.', ejemplos: [
    { red: 'X', dia: '2026-12-02', texto: 'Si hay subsidio para los dueños del negocio, que también haya para quien no tiene con qué.' },
    { red: 'X', dia: '2026-12-07', texto: 'Aunque nadie se colara, el fondo que sostiene el sistema seguiría en rojo.' }] },
  { id: 'servicio', familia: 'critica', nombre: 'El servicio no lo vale', que: 'Las demoras, el precio y el mal servicio quitan las ganas de pagar.', ejemplos: [
    { red: 'X', dia: '2026-11-10', texto: 'Uno paga, pero con tantas demoras y sin quién oriente dan ganas de dejar de hacerlo.' },
    { red: 'X', dia: '2026-11-18', texto: 'Cuando un viaje corto se vuelve de tres horas, el que se siente robado es el que pagó.' }] },

  { id: 'chiste', familia: 'sin', nombre: 'Chistes e ironías', que: 'Se ríen del colado, del control o del anuncio. Los que se burlan del cuerpo de una persona no se muestran.', ejemplos: [
    { red: 'X', dia: '2026-12-01', texto: 'Qué falta de respeto la de esos guardas, que no dejan colarse tranquilo.' }] },
  { id: 'informa', familia: 'sin', nombre: 'Noticias y cifras', que: 'Noticias, cifras y publicaciones institucionales que mencionan la evasión sin discutirla.', ejemplos: [] },
  { id: 'otro', familia: 'sin', nombre: 'Otros', que: 'Casos sueltos, como la reventa de pasajes o funcionarios que se cuelan, y respuestas demasiado cortas.', ejemplos: [] },
]
export const ARGUMENTO = Object.fromEntries(ARGUMENTOS.map((a) => [a.id, a]))
