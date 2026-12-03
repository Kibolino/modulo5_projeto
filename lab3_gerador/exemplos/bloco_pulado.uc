// Um bloco que o if pula: AMEM e DMEM sao pulados juntos. (No Lab 1, sem
// DMEM, este programa imprimia 14.)
// espera: aceito
// execucao: -> 10
{ int a; a = 7;
  if (false) { int b; b = 1; }
  { int c; c = 3; print(a + c); } }
