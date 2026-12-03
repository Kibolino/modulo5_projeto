// Armadilha da Secao 4.4: comparar com float emite CONV, que o MEPA nao tem.
// espera: aceito
// contem: CONV
{ float f; f = 2.5; if (f > 1) print(1); }
