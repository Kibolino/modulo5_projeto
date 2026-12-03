// Varios blocos irmaos: DMEM devolve a memoria, mas o OFFSET nao volta atras.
// A folga ("AMEM 8") alinha a pilha antes do ultimo bloco. A referencia
// imprime 2 aqui (a variavel e fica acima do topo da pilha).
// espera: aceito
// contem: AMEM 8	; folga
// execucao: -> 6
{ int a; a = 1;
  { int b; b = 2; }
  { int c; c = 3; }
  { int d; d = 4; }
  { int e; e = 5; print(a + e); } }
