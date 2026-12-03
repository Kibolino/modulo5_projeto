// Secao 3.2 (Sua vez): o 'a' interno fica no endereco 4, nao 0.
// espera: aceito
// contem: a address: 4
// saida: 1
{ int a; a = 1;
  { int a; a = 2; }
  print(a); }
