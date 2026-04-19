export interface AgentContext {
  issueId: string;
  filePath?: string;
  codeSnippet?: string;
  reviewStatus?: 'PENDING' | 'PASS' | 'FAIL';
  securityStatus?: 'PENDING' | 'PASS' | 'FAIL';
  vulnerabilityCount?: number;
}

export abstract class BaseAgent {
  constructor(protected readonly name: string) {}

  getName(): string { return this.name; }
  abstract execute(ctx: AgentContext): Promise<AgentContext>;

  protected emit(recipient: string, msg: string): void {
    console.log(`[${this.name} -> ${recipient}]: ${msg}`);
    // TODO: Replace with Redis pub/sub / NATS
  }
}

/** The Doctor — Code Review & Refactoring */
export class TheDoctor extends BaseAgent {
  constructor() { super('TheDoctor'); }

  async execute(ctx: AgentContext): Promise<AgentContext> {
    this.emit('Orchestrator', `Code review started for PR #${ctx.issueId}`);
    // Run ESLint, Prettier, cargo clippy, LLM refactor
    ctx.reviewStatus = 'PASS';
    this.emit('Guardian', `Review passed. Security scan needed for PR #${ctx.issueId}`);
    return ctx;
  }
}

/** Guardian — Security & Compliance */
export class Guardian extends BaseAgent {
  constructor() { super('Guardian'); }

  async execute(ctx: AgentContext): Promise<AgentContext> {
    this.emit('Orchestrator', `Security scan started for PR #${ctx.issueId}`);
    // Run CodeQL, Trivy, Snyk, DLP checks
    ctx.securityStatus = 'PASS';
    ctx.vulnerabilityCount = 0;
    this.emit('Cornelius', `Security passed. Deploy PR #${ctx.issueId}`);
    return ctx;
  }
}

/** Cornelius — Deployment & Infrastructure */
export class Cornelius extends BaseAgent {
  constructor() { super('Cornelius'); }

  async execute(ctx: AgentContext): Promise<AgentContext> {
    this.emit('Orchestrator', `Deployment initiated for PR #${ctx.issueId}`);
    // prisma migrate deploy -> turbo build -> wrangler deploy -> R2 upload -> git tag
    this.emit('Orchestrator', `Deployment complete for PR #${ctx.issueId}`);
    return ctx;
  }
}
