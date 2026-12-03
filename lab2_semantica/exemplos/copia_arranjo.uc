// a = b com arranjos compativeis (matches): copia TODAS as posicoes (CRVM/ARVM 12).
// espera: aceito
// contem: ARVM 12
// saida: 7 9
{ int[3] a; int[3] b;
  a[1] = 7; a[2] = 9;
  b = a;
  print(b[1]); print(b[2]); }
