// Secao 2.3 (Sua vez): com o offset global a saida e 2 e 1.
// espera: aceito
// contem: y address: 4
// execucao: -> 2 1
{ int x; x = 1; { int y; y = x + 1; print(y); } print(x); }
