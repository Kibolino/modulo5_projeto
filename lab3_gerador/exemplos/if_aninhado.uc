// if aninhado e else pendente: o else fica com o if mais proximo.
// espera: aceito
// execucao: 1 1 -> 11
// execucao: 1 0 -> 10
// execucao: 0 1 -> 0
{ int a; int b; read(a); read(b);
  if (a == 1) if (b == 1) print(11); else print(10); else print(0); }
