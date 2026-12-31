/**
 * Tipos do servidor local (dash/servidor.py), copiados do contrato dash/API.md da ferramenta.
 * Regra: nenhum campo aqui que não esteja no dash/API.md. O que é só da tela fica em tipos à parte.
 */

// ---------- §2 Objeto vaga ----------

export type Plataforma =
  | "Indeed"
  | "LinkedIn"
  | "Gupy"
  | "InHire"
  | "Catho"
  | "Startup Jobs"
  | "Nerdin"
  | "InfoJobs"
  | "Vagas.com"
  | "Jobbol"
  | "EY"
  | "JobGether"
  | "FullStack"
  | "MyGreenhouse"
  | "Remotive"
  | "Himalayas"
  | "RemoteOK"
  | "Jobicy"
  | "We Work Remotely"
  | "Get on Board"
  | "Greenhouse"
  | "Lever"
  | "Ashby"
  | "Teamtailor"
  | "Site da empresa"
  | "Outra"

export const PLATAFORMAS: Plataforma[] = [
  "Indeed",
  "LinkedIn",
  "Gupy",
  "InHire",
  "Catho",
  "Startup Jobs",
  "Nerdin",
  "InfoJobs",
  "Vagas.com",
  "Jobbol",
  "EY",
  "JobGether",
  "FullStack",
  "MyGreenhouse",
  "Remotive",
  "Himalayas",
  "RemoteOK",
  "Jobicy",
  "We Work Remotely",
  "Get on Board",
  "Greenhouse",
  "Lever",
  "Ashby",
  "Teamtailor",
  "Site da empresa",
  "Outra",
]

export type Origem = "busca" | "link" | "manual"
export type Triagem = "pendente" | "seguir" | "visitada" | "fora"
export type Etapa = "salva" | "aplicada" | "entrevista" | "proposta" | "encerrada"
export type Resultado = "nao_aprovado" | "desisti" | "cancelada" | "sem_resposta" | "contratado"
export type ModeloTrabalho = "remoto" | "hibrido" | "presencial" | "nao_informado"
export type Senioridade = "junior" | "pleno" | "senior"
export type Area = "nacional" | "internacional"
export type TipoEmprego = "tempo_integral" | "pj" | "meio_periodo" | "estagio" | "temporario"
export type AnaliseStatus = "pendente" | "feita" | "sem_dados" | "sem_analise"
export type EstadoKit = "a_fazer" | "pronto" | "nao_se_aplica"

export interface Frase {
  frase?: string
}

export interface Kit {
  estados?: Record<string, EstadoKit>
  extras?: string[]
  removidos?: string[]
}

export interface Lembretes {
  base?: string
  parar?: boolean
  follow1?: "feito" | "dispensado"
  follow2?: "feito" | "dispensado"
  agradecimento?: "feito" | "dispensado"
}

export interface ItemChecklist {
  item: string
  rotulo: string
  origem: "vaga" | "analise" | "anuncio" | "pessoa"
  estado: EstadoKit
  frase?: string
  acao: "curriculo" | "carta" | "respostas" | "candidatar" | null
  extra?: string // o texto do item que a pessoa acrescentou
  base?: { nome: string; url: string; idioma: string }
  falta_base?: "pt" | "en"
}

export interface LembretePendente {
  tipo: "follow1" | "follow2" | "agradecimento"
  rotulo: string
  desde: string
  base: string
}

export interface Integridade {
  veredito: "limpo" | "atencao"
  contagens: Partial<Record<"invisiveis" | "adulteracao" | "instrucoes" | "alfabetos" | "ocultos" | "links_ocultos", number>>
  citacoes: { tipo: "instrucao" | "alfabetos" | "adulteracao" | "oculto" | "link_oculto"; trecho: string }[]
}

export interface OrigemLink {
  tipo: "portal" | "ats" | "nao_verificada"
  dominio: string
  nome?: string
}

export interface Vaga {
  // identidade e origem
  id: string // ^[A-Za-z0-9_.:-]{1,64}$
  origem?: Origem
  plataforma: Plataforma | string
  outras_plataformas?: string[]
  formato?: "post"
  busca_id?: string
  termos?: string[]
  grupos?: string[]
  encontrada_em?: string
  criada_em?: string
  atualizada_em?: string
  /** a vaga arquivada pela limpeza (spec 054): só a ficha curta */
  arquivada_em?: string | null
  // anúncio
  titulo: string
  empresa: string
  /** calculado pelo servidor: a empresa está hoje na lista de exclusão dos filtros (spec 055) */
  empresa_excluida?: boolean
  local?: string
  url?: string
  url_candidatura?: string
  /** Candidatura assistida ligada nesta vaga (spec 027, chave por vaga). */
  candidatura_assistida?: { ligada: boolean; em: string }
  ats?: "greenhouse" | "lever" | "ashby" | "teamtailor"
  publicada_em?: string | null
  descricao?: string
  descricao_pendente?: boolean
  /** A vaga deixou de estar disponível no portal. */
  fora_do_ar_em?: string
  /** Tentativas feitas para ler a descrição pelo sistema. */
  leitura_tentativas?: number
  /** Data ISO de quando a pessoa colou a descrição (spec 057). */
  descricao_colada?: string
  salario?: string
  moeda?: string
  idioma?: string
  tipo?: string
  remoto?: boolean
  modelo_trabalho?: ModeloTrabalho
  tipo_emprego?: TipoEmprego[]
  area?: Area
  pais_vaga?: string
  restricao_local?: string
  sinais?: string[]
  /** Filtro de integridade do texto (spec 034): o que foi tirado ou apontado na descrição. */
  integridade?: Integridade
  /** De quem é o domínio do link (spec 034), nas vagas do Adicionar Vaga. */
  origem_link?: OrigemLink
  // triagem e quadro
  triagem: Triagem
  triada_em?: string | null
  motivo_fora?: string[]
  etapa: Etapa | null
  etapa_em?: string | null
  resultado?: Resultado | null
  entrevista_em?: string | null
  anotacao?: string // até 5.000
  email_candidatura?: string
  assunto_candidatura?: string
  kit?: Kit
  lembretes?: Lembretes
  curriculos?: string[]
  documentos?: { tipo: string; nome: string; criado_em: string }[]
  post_id?: string
  publicado_por?: string
  // análise
  analise_status?: AnaliseStatus
  aderencia?: number // 0-100
  nota_sem_descricao?: boolean
  /** A nota provisória saiu pelos dados do portal, sem a descrição (spec 057). */
  nota_dados_portal?: boolean
  /** Funções do portal, por exemplo "Scrum Master" (spec 057). */
  funcoes?: string[]
  /** Experiência informada pelo portal, por exemplo "Senior (5-10 years)" (spec 057). */
  experiencia?: string
  /** Tipo de contrato informado pelo portal (spec 057). */
  contrato_portal?: string
  resumo?: string
  encaixe?: string[]
  lacunas?: string[]
  alertas?: string[]
  senioridade?: Senioridade[]
  senioridade_origem?: "declarada" | "sugerida"
  analise_provedor?: string
  analise_modelo?: string
  analisada_em?: string
  autorizacao?: { valor: "patrocina" | "nao_precisa" | "omisso" | "nao_patrocina" } & Frase
  ingles?: { nivel: "nao_pede" | "basico" | "intermediario" | "fluente" | "nativo" } & Frase
  contratacao?: ({
    valor: "contractor" | "eor" | "empregado_brasil" | "relocation" | "clt" | "pj"
  } & Frase)[]
  fuso?: { texto: string } & Frase
  riscos?: ({ tipo: "remuneracao" | "remoto_hibrido" } & Frase)[]
  pede?: ({
    item: "curriculo_ingles" | "carta" | "formulario" | "portfolio" | "teste" | "video"
  } & Frase)[]
  sistema_candidatura?: string
  /** O que o anúncio pede (spec 045); ausente = ainda não lido. */
  requisitos?: Requisitos
  // calculados
  checklist?: ItemChecklist[]
  lembretes_pendentes?: LembretePendente[]
}

/** Requisitos do anúncio (spec 045): só o que ele diz; experiência não é habilidade. */
export interface Requisitos {
  habilidades: { nome: string; tipo: "tecnica" | "comportamental"; exigida: boolean }[]
  certificacoes: { nome: string; tipo: "certificacao" | "curso"; exigida: boolean }[]
  experiencia?: { anos: number | null; em: string; frase: string }
  formacao?: { nivel: "tecnico" | "graduacao" | "pos" | "mestrado" | "doutorado"; areas: string[]; frase: string }
  idiomas: { idioma: string; nivel: "basico" | "intermediario" | "fluente" | "nativo"; frase: string }[]
  lido_em: string
  provedor?: string
  modelo?: string
}

/** Campos que o PATCH /api/vagas/{id} aceita (§3.1). Outro campo = 400 "campo não editável". */
export interface CamposEditaveis {
  triagem?: Triagem
  etapa?: Etapa | null
  resultado?: Resultado | null
  etapa_em?: string | null
  triada_em?: string | null
  entrevista_em?: string | null
  anotacao?: string
  email_candidatura?: string
  assunto_candidatura?: string
  kit?: Kit
  lembretes?: Lembretes
}

// ---------- §1 e §3.13 ----------

export interface ErroApi extends Error {
  status: number // 0 = sem resposta (servidor fora do ar)
  dados: any
}

/** A IA principal falhou na última tentativa (spec 032). `em_uso`: a reserva que respondeu depois da falha. */
export interface AlertaIA {
  nome: string
  modelo: string
  motivo: string
  em: string
  em_uso?: { nome: string; modelo: string } | null
}

export interface Versao {
  versao: number
  analisando?: boolean
  ia_erro?: { motivo: string; em: string } | null
  ia_alerta?: AlertaIA | null
  busca?: { situacao: SituacaoBusca; origem?: string }
  verificando?: string[]
  /** a vaga forçada em verificação agora; as outras de verificando esperam a vez (spec 056) */
  verificando_agora?: string | null
  /** O passo atual de cada vaga no Forçar verificar, em uma frase. */
  etapas?: Record<string, string>
  /** Vagas aguardando busca ou espera de portal (spec 057). ate vem como "AAAA-MM-DDTHH:MM" local. */
  aguardando?: Record<string, { motivo: "busca" | "espera"; portal?: string; ate?: string }>
  falhas?: Record<string, { motivo: string; em: string }>
}

// ---------- §3.1 última busca ----------

export interface UltimaBusca {
  id?: string
  data?: string
  termos?: string[]
  brutas?: number
  avaliadas?: number
  fora_criterios?: number
  com_nota?: boolean
  fontes?: string[]
  janela_horas?: number
  resumo?: string
  consultas?: number
  excluidas_titulo?: number
  ja_vistas?: number
  candidatas?: number
  fortes?: number
  boas?: number
  parciais?: number
  baixas?: number
  origem?: string
  situacao?: string
}

// ---------- §3.2 adicionar vaga ----------

export interface InfoIA {
  disponivel: boolean
  local: boolean
  provedor: string
  modelo: string
}

export interface ParcialVaga {
  url?: string
  plataforma?: string
  formato?: "post"
  post_id?: string
  descricao?: string
  empresa?: string
  publicado_por?: string
  area?: Area
  pais_vaga?: string
  titulo?: string
  local?: string
}

export interface RespostaLink {
  vaga?: Vaga
  nova?: boolean
  analise_automatica?: boolean
  post?: { id: string; url: string; texto: string; autor?: string; autor_tipo?: string }
  parcial?: ParcialVaga
  ia?: InfoIA
  /** Link de vaga do Greenhouse, do Lever, do Ashby, do Teamtailor ou da EY: a empresa e se ela já é acompanhada (specs 031 e 042). */
  empresa?: { sistema: string; id: string; nome: string; url: string; acompanhada: boolean }
}

export interface CamposExtraidos {
  campos: {
    titulo?: string
    empresa?: string
    local?: string
    url?: string
    email_candidatura?: string
    assunto_candidatura?: string
  }
  parece_vaga: boolean
  vagas: number
  provedor: string
  modelo: string
}

export interface NovaVaga {
  titulo: string
  empresa: string
  plataforma?: string
  url?: string
  local?: string
  descricao?: string // até 20.000
  etapa?: "relatorio" | Etapa
  area?: Area
  pais_vaga?: string
  email_candidatura?: string
  assunto_candidatura?: string
  formato?: "post"
  post_id?: string
  publicado_por?: string
}

export interface RespostaNovaVaga {
  vaga: Vaga
  nova: boolean
  analise_automatica?: boolean
}

// ---------- §3.3 busca e descrições pendentes ----------

export type SituacaoBusca =
  | "ociosa"
  | "consultando"
  | "descricoes"
  | "gravando"
  | "cancelando"
  | "concluida"
  | "cancelada"
  | "falha"
  | "interrompida"
  | "externa"
  | "aguardando_login"

export interface EsperaPortal {
  portal: string
  ate: string
  motivo: string
}

export interface CobrancaIA {
  ligada: boolean
  nome: string
  modelo: string
  cobranca: "uso" | "assinatura" | "gratuito" | ""
}

export interface PlanoBusca {
  filtros_ok: boolean
  perfil_ok: boolean
  consultas: number
  portais: string[]
  cargos: string[]
  janela_horas: number
  resumo: string
  estimativa_min: number
  ia: CobrancaIA
  ultima: { origem?: string; situacao?: string; inicio?: string; fim?: string } | null
  proxima_em: string | null
  recente: boolean
  espera: EsperaPortal[]
  so_espera: boolean
  aviso_cargos?: string
  aviso_pausa?: string
  /** Portal com login ligado mas sem conexão (spec 041): a busca segue sem ele. */
  aviso_login?: string | null
}

export interface EstadoBusca {
  situacao: SituacaoBusca
  origem?: string
  inicio?: string
  fim?: string
  com_nota?: boolean
  feitas?: number
  total?: number
  encontradas?: number
  consulta?: { portal: string; cargo: string; grupo?: string } | null
  descricoes?: { lidas: number; total: number } | null
  erros?: string[]
  mensagem?: string
  resumo?: {
    brutas: number
    novas: number
    fora_criterios: number
    ja_vistas: number
    excluidas_titulo: number
    fora_da_janela: number
    busca_id?: string
    com_nota: boolean
    pendentes?: number
    completadas?: number
    bloqueados?: string[]
    retomada_as?: string | null
  } | null
  /** Em buscas de origem "retomada" (spec 064): a retomada que está rodando. */
  retomada?: { nome: string; portal: string }
  analise?: { rodando: boolean; faltam: number; erro: { motivo: string; em: string } | null }
  pode_alterar?: boolean
  /** Em "aguardando_login": o portal com login que espera a pessoa entrar na janela da ferramenta (spec 041). */
  login?: { portal: string; rotulo: string; ate: string } | null
}

// ---------- agendamento da busca (spec 064) ----------

export interface Agendamento {
  ligado: boolean
  horario: string
  continuar: boolean
  completar: boolean
}

export interface LeiturasAgendamento {
  pendentes: number
  ultima: string | null
  proxima: string | null
  lidas_hoje: number
  espera: { portal: string; ate: string; motivo: string }[]
}

export interface LimpezaAutomatica {
  ligada: boolean
  dias: number
  ultima: { em: string; removidas: number; nao_removidas: number } | null
  proxima: string | null
}

export interface PreviaLimpezaAutomatica {
  total: number
  com_documentos: number
  com_anotacao: number
}

export interface RetomadaAgendada {
  nome: string
  portal: string
  proxima: string
  em_espera_ate: string | null
  consultas: number
  descricoes: number
  tentativas: number
  criada_em: string
  origem_busca: string
}

export interface EventoAgendamento {
  tipo: "agendada" | "retomada"
  situacao: string
  portal?: string
  em: string
  motivo?: string | null
}

export interface EstadoAgendamento {
  agendamento: Agendamento
  proxima: string | null
  leituras: LeiturasAgendamento
  limpeza_automatica: LimpezaAutomatica
  hoje: {
    situacao: "rodou" | "pulada" | "perdida" | "falha" | "devida" | "rodando"
    em?: string
    motivo?: string | null
  } | null
  retomadas: RetomadaAgendada[]
  historico: EventoAgendamento[]
  aviso_login: string | null
  pode_alterar: boolean
}

// ---------- portais com login (spec 041) ----------

/** Portal que só mostra a busca depois do login (opcoes.fontes_login de GET /api/config). */
export interface FonteLogin {
  nome: string
  rotulo: string
  termos: string
  aviso_risco: string
  aviso_login: string
}

export type SituacaoPortalLogin = "desligado" | "em_espera" | "desconectado" | "conectado"

/** Um portal de GET /api/portais-login: ligado na configuração salva, conexão e espera depois de bloqueio. */
export interface PortalLogin extends FonteLogin {
  ligado: boolean
  conectado: boolean
  situacao: SituacaoPortalLogin
  espera: { ate: string; motivo: string } | null
}

export interface PortaisLogin {
  /** Edge ou Chrome neste computador (a janela da ferramenta precisa de um deles). */
  navegador: boolean
  portais: PortalLogin[]
}

export interface EstadoPendentes {
  situacao: "parada" | "lendo" | "pronta" | "erro"
  lidas?: number
  total?: number
  inicio?: string
  completadas?: number
  restantes?: number
  erros?: string[]
  fim?: string
  mensagem?: string
  pendentes?: number
  espera?: EsperaPortal[]
  pode_alterar?: boolean
}

/** Limpeza de vagas antigas (spec 054). */
export type GrupoLimpeza = "fora" | "pendente" | "dispensadas" | "sem_resposta"
export type ResultadoLimpeza = "nao_aprovado" | "desisti" | "cancelada" | "sem_resposta" | "sem_resultado"
export interface CriterioGrupo {
  ligado: boolean
  dias: number
}
export interface CriteriosLimpeza {
  fora: CriterioGrupo
  pendente: CriterioGrupo & { nota_abaixo_de: number | null }
  dispensadas: CriterioGrupo & { resultados: ResultadoLimpeza[] }
  sem_resposta: CriterioGrupo
}
export interface EstadoLimpeza {
  criterios: CriteriosLimpeza
  arquivadas: number
  tamanho_kb: number
}
export interface VagaNaPrevia {
  id: string
  titulo: string
  empresa: string
  plataforma: string
  dias: number
  destaques: string[]
}
export interface GrupoNaPrevia {
  acao: "arquivar" | "encerrar"
  ligado: boolean
  dias: number
  vagas: VagaNaPrevia[]
}
export interface PreviaLimpeza {
  grupos: Record<GrupoLimpeza, GrupoNaPrevia>
  total: number
  destacadas: number
  arquivadas: number
  tamanho_kb: number
}
export interface RespostaAplicarLimpeza {
  arquivadas: number
  encerradas: number
  ignoradas: string[]
  antes_kb: number
  depois_kb: number
  backup: string | null
  nao_arquivadas?: { id: string; motivo: string }[]
}

/** Vagas repetidas (spec 058). */
export interface ResumoRepetida {
  id: string
  titulo: string
  empresa: string
  plataforma: string
  etapa: string | null
  triagem: string | null
  aderencia: number | null
  tem_descricao: boolean
}

export interface GrupoRepetido {
  ids: string[]
  principal: ResumoRepetida
  outras: ResumoRepetida[]
  etapa_final: string | null
}

export interface RespostaJuntar {
  juntados: number
  vagas: number
  ignorados: string[][]
  backup: string | null
}

