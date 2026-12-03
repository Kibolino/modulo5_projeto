// Secao 4.1 e Armadilha da Secao 5.3: if (x == 0) x = 1 deve imprimir 1.
// espera: aceito
// execucao: 0 -> 1
// execucao: 7 -> 7
{ int x; read(x);
  if (x == 0) x = 1;
  print(x); }
