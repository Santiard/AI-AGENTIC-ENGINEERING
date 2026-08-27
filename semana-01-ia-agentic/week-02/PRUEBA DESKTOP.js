function obtenerPermutaciones(arr) {
  const resultado = [];
  function backtrack(depth) {
    // 1. CASO BASE: Si llegamos a la última posición, guardamos la permutación
    if (depth === arr.length - 1) {
      console.log('Permutación encontrada:', [...arr]); // Imprime en tiempo real
      resultado.push([...arr]); // Guardamos una copia del arreglo
      return;
    }
    // 2. EXPLORACIÓN: Probar cada elemento disponible para la posición actual
    for (let i = depth; i < arr.length; i++) {
      // PASO A: ELEGIR (Swap) -> Ponemos el candidato en la casilla actual
      [arr[depth], arr[i]] = [arr[i], arr[depth]];
      // PASO B: EXPLORAR -> Avanzamos a resolver la siguiente casilla
      backtrack(depth + 1);
      // PASO C: DESHACER (Unswap / Backtrack) -> Dejamos todo como estaba
      [arr[depth], arr[i]] = [arr[i], arr[depth]];
    }
  }
  backtrack(0);
  return resultado;
}
// Ejemplo de uso:
console.log(obtenerPermutaciones(['A', 'B', 'C'])); 