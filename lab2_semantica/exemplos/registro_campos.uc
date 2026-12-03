// Campos com deslocamento relativo: a em 0, c em 4, b em 5.
// espera: aceito
// contem: CRCT 5
// saida: 3
{ record { int a; char c; int b; } r;
  r.a = 1; r.b = 2;
  print(r.a + r.b); }
