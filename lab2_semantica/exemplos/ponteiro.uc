// p = &x e #p = e (escrita pelo apontado).
// espera: aceito
// saida: 8
{ int x; int # p;
  x = 7; p = &x;
  #p = #p + 1;
  print(x); }
