export const perfis = ["operador-1", "operador-2", "supervisor"] as const;
export function lerQuantidade(valor: string) {
  if (!/^\d{1,6}$/.test(valor)) return null;
  return Number(valor);
}
export type Tarefa = { sku: string; nome: string; rodada: number };
export type Item = {
  sku: string;
  nome: string;
  esperado: number;
  primeira: number | null;
  segunda: number | null;
  final: number | null;
  ajuste: number | null;
  motivo: string | null;
  revisor: string | null;
};
export type Visao = {
  id: string;
  local: string;
  encerrada: boolean;
  perfil: string;
  tarefas?: Tarefa[];
  itens?: Item[];
  movimentos?: { sku: string; variacao: number; autor: string }[];
};
