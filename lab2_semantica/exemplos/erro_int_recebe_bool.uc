// Desafio 6.1, item 4: bool nao e numerico, entao int x = bool b e recusado
// (compare com char_recebe_int.uc, que e aceito).
// espera: tipos int e bool são incompatíveis
{ int x; bool b; b = true; x = b; }
