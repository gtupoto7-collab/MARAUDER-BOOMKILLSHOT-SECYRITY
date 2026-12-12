import { CONFIG } from "./config.js";
import { AGENTS } from "./agents.js";
import { runSecurityTool } from "./security-tools.js";

function clipText(value, maxChars = 8000) {
  const text = String(value ?? "");
  if (text.length <= maxChars) return text;
  return text.slice(0, maxChars) + "\n...[TRUNCATED]...";
}

function resolveAgent(role, fallbackName, fallbackPrompt) {
  if (!AGENTS) {
    return { name: fallbackName, prompt: fallbackPrompt };
  }
  if (Array.isArray(AGENTS)) {
    return AGENTS.find(a => a.role === role) || { name: fallbackName, prompt: fallbackPrompt };
  }
  return AGENTS[role] || { name: fallbackName, prompt: fallbackPrompt };
}

function checkVerification(verifier, content) {
  if (!verifier) {
    return { passed: true, status: "PASS", score: 100, issues: [] };
  }

  if (typeof verifier.verify === "function") {
    const res = verifier.verify(content);
    const failed = Array.isArray(res.checks)
      ? res.checks.filter(c => !c.passed).map(c => c.name)
      : [];
    return {
      passed: res.status === "PASS",
      status: res.status || "PASS",
      score: typeof res.score === "number" ? res.score : 100,
      issues: failed
    };
  }

  if (typeof verifier.verifyOutput === "function") {
    const res = verifier.verifyOutput(content);
    return {
      passed: Boolean(res.passed),
      status: res.passed ? "PASS" : "WARNING",
      score: res.passed ? 100 : 50,
      issues: res.issues || []
    };
  }

  return { passed: true, status: "PASS", score: 100, issues: [] };
}

export class ArtexOrchestrator {
  constructor({ gateway, memory, verifier, logger = null }) {
    this.gateway = gateway;
    this.memory = memory;
    this.verifier = verifier;
    this.logger = logger;
  }

  async log(level, message, meta = {}) {
    if (!this.logger) return;
    if (level === "error" && typeof this.logger.error === "function") {
      await this.logger.error(message, meta);
    } else if (level === "warn" && typeof this.logger.warn === "function") {
      await this.logger.warn(message, meta);
    } else if (typeof this.logger.info === "function") {
      await this.logger.info(message, meta);
    }
  }

  async invokeRole({ role, systemPrompt, userPrompt, maxRepairs = CONFIG.maxRepairs }) {
    const meta = this.gateway.router?.getRoleMeta?.(role) || {};
    const isRaw = Boolean(meta.raw_mode);

    let messages = isRaw
      ? [{ role: "user", content: userPrompt }]
      : [
          { role: "system", content: systemPrompt },
          { role: "user", content: userPrompt }
        ];

    let attempt = 0;
    let response = null;
    let verification = null;

    while (attempt <= maxRepairs) {
      attempt += 1;
      response = await this.gateway.chat({ role, messages });
      verification = checkVerification(this.verifier, response.content);

      if (verification.passed) {
        break;
      }

      await this.log("warn", "Verifier requested response fix", {
        role,
        model: response.model,
        attempt,
        issues: verification.issues
      });

      messages = [
        ...messages,
        { role: "assistant", content: response.content },
        {
          role: "user",
          content: `Поправи отговора си спрямо проверките: ${verification.issues.join(", ")}. Запази точните факти и защитните стъпки.`
        }
      ];
    }

    return {
      role,
      modelUsed: response.model,
      content: response.content,
      durationMs: response.durationMs ?? null,
      verification
    };
  }

  async summarize({ role, source, focus, rawData }) {
    const meta = this.gateway.router?.getRoleMeta?.(role) || {};
    const maxChars = Number(meta.max_input_chars || 12000);
    const trimmed = clipText(rawData, maxChars);

    return this.invokeRole({
      role,
      maxRepairs: 1,
      systemPrompt: [
        `Ти си ${meta.title || role} в ARTEX SECURITY.`,
        "Обобщи подадените данни стегнато, структурирано и фактологично на български.",
        "Не измисляй резултати или сканирания, които не присъстват в текста."
      ].join(" "),
      userPrompt: [
        `Източник: ${source}`,
        focus ? `Фокус: ${focus}` : null,
        "Данни:",
        trimmed
      ]
        .filter(Boolean)
        .join("\n\n")
    });
  }

  async runPipeline({
    objective,
    target = ".",
    toolName = null,
    stages = ["recon", "code", "api", "incident", "report"]
  }) {
    if (!objective || !String(objective).trim()) {
      throw new Error("Missing pipeline objective");
    }

    if (typeof this.memory?.init === "function") {
      await this.memory.init();
    }

    const recalled = typeof this.memory?.recall === "function"
      ? this.memory.recall(objective, 4)
      : [];

    const ctx = {
      objective: String(objective).trim(),
      target,
      recalled,
      toolOutput: null,
      reconSummary: null,
      reconAnalysis: null,
      codeFirstAudit: null,
      codeSecondReview: null,
      apiAudit: null,
      apiSummary: null,
      incidentAssessment: null,
      finalReport: null
    };

    const trace = [];

    if (toolName) {
      try {
        ctx.toolOutput = await runSecurityTool(toolName, target);
        await this.log("info", "Pipeline tool finished", { toolName, target });
      } catch (err) {
        ctx.toolOutput = {
          tool: toolName,
          target,
          completed: false,
          error: err.message
        };
        await this.log("warn", "Pipeline tool error", { toolName, error: err.message });
      }
    }

    // 1. recon-master + kraken-x9 summarizer
    if (stages.includes("recon")) {
      const reconAgent = resolveAgent(
        "recon",
        "RECON MASTER",
        "Извършваш разрешено разузнаване, картографиране на повърхността и планиране на проверки."
      );

      let prompt = `Задача: ${ctx.objective}\nЦел: ${ctx.target}`;

      if (ctx.toolOutput) {
        const sumRes = await this.summarize({
          role: "recon_summarizer",
          source: `tool:${toolName || "recon"}`,
          focus: "Резюме на recon/tool изхода за recon-master",
          rawData: JSON.stringify(ctx.toolOutput, null, 2)
        });
        ctx.reconSummary = sumRes.content;
        trace.push({
          stage: "recon_summarizer",
          role: "recon_summarizer",
          model: sumRes.modelUsed,
          verification: sumRes.verification
        });
        prompt += `\n\nРезюме от kraken-x9:\n${ctx.reconSummary}`;
      }

      if (ctx.recalled.length > 0) {
        prompt += `\n\nПредходни бележки от паметта:\n${clipText(JSON.stringify(ctx.recalled, null, 2), 2000)}`;
      }

      const reconRes = await this.invokeRole({
        role: "recon",
        systemPrompt: `Ти си ${reconAgent.name} в ARTEX SECURITY. ${reconAgent.prompt} Разграничавай факти, предположения и препоръки на български.`,
        userPrompt: prompt
      });

      ctx.reconAnalysis = reconRes.content;
      trace.push({
        stage: "recon_master",
        role: "recon",
        model: reconRes.modelUsed,
        verification: reconRes.verification
      });
    }

    // 2. code-auditor + marauder-coder втори review
    if (stages.includes("code")) {
      const codeAgent = resolveAgent(
        "code",
        "CODE AUDITOR",
        "Извършваш одит на код за уязвимости, грешки в конфигурацията и рискови зависимости."
      );

      const firstAudit = await this.invokeRole({
        role: "code",
        systemPrompt: `Ти си ${codeAgent.name} в ARTEX SECURITY. ${codeAgent.prompt} Посочи рискове и конкретни защитни корекции на български.`,
        userPrompt: [
          `Задача: ${ctx.objective}`,
          `Цел: ${ctx.target}`,
          ctx.reconAnalysis ? `Контекст от recon-master:\n${clipText(ctx.reconAnalysis, 3500)}` : null
        ]
          .filter(Boolean)
          .join("\n\n")
      });

      ctx.codeFirstAudit = firstAudit.content;
      trace.push({
        stage: "code_auditor",
        role: "code",
        model: firstAudit.modelUsed,
        verification: firstAudit.verification
      });

      const secondReview = await this.invokeRole({
        role: "code_reviewer_secondary",
        systemPrompt: "Ти си marauder-coder (втори security code reviewer) в ARTEX SECURITY. Провери първия одит за пропуснати edge cases, рискове при корекциите и допълнителни защитни мерки на български.",
        userPrompt: [
          `Задача: ${ctx.objective}`,
          `Първи одит от code-auditor:\n${clipText(ctx.codeFirstAudit, 4000)}`
        ].join("\n\n")
      });

      ctx.codeSecondReview = secondReview.content;
      trace.push({
        stage: "code_second_review",
        role: "code_reviewer_secondary",
        model: secondReview.modelUsed,
        verification: secondReview.verification
      });
    }

    // 3. api-armor + dark-mega summarizer
    if (stages.includes("api")) {
      const apiAgent = resolveAgent(
        "api",
        "API ARMOR",
        "Одитираш API endpoints, автентикация, авторизация, валидация, rate limiting и уеб защита."
      );

      const apiRes = await this.invokeRole({
        role: "api",
        systemPrompt: `Ти си ${apiAgent.name} в ARTEX SECURITY. ${apiAgent.prompt} Анализирай API/уеб сигурността и дай конкретни мерки на български.`,
        userPrompt: [
          `Задача: ${ctx.objective}`,
          ctx.reconSummary ? `Recon резюме:\n${clipText(ctx.reconSummary, 2000)}` : null,
          ctx.codeSecondReview ? `Втори code review:\n${clipText(ctx.codeSecondReview, 3000)}` : null
        ]
          .filter(Boolean)
          .join("\n\n")
      });

      ctx.apiAudit = apiRes.content;
      trace.push({
        stage: "api_armor",
        role: "api",
        model: apiRes.modelUsed,
        verification: apiRes.verification
      });

      const apiSum = await this.summarize({
        role: "webscan_summarizer",
        source: "api_armor_audit",
        focus: "Критични API/уеб находки и приоритетни мерки",
        rawData: ctx.apiAudit
      });

      ctx.apiSummary = apiSum.content;
      trace.push({
        stage: "webscan_summarizer",
        role: "webscan_summarizer",
        model: apiSum.modelUsed,
        verification: apiSum.verification
      });
    }

    // 4. ir-commander оценка на риска и план за реакция
    if (stages.includes("incident")) {
      const irAgent = resolveAgent(
        "incident",
        "IR COMMANDER",
        "Оценяваш риска, координираш incident response и определяш стъпки за containment и recovery."
      );

      const irRes = await this.invokeRole({
        role: "incident",
        systemPrompt: `Ти си ${irAgent.name} в ARTEX SECURITY. ${irAgent.prompt} Определи ниво на риск и ясен план за реакция на български.`,
        userPrompt: [
          `Задача: ${ctx.objective}`,
          ctx.reconAnalysis ? `RECON:\n${clipText(ctx.reconAnalysis, 2000)}` : null,
          ctx.codeSecondReview ? `CODE REVIEW:\n${clipText(ctx.codeSecondReview, 2000)}` : null,
          ctx.apiSummary ? `API / WEB SUMMARY:\n${clipText(ctx.apiSummary, 2000)}` : null
        ]
          .filter(Boolean)
          .join("\n\n")
      });

      ctx.incidentAssessment = irRes.content;
      trace.push({
        stage: "ir_commander",
        role: "incident",
        model: irRes.modelUsed,
        verification: irRes.verification
      });
    }

    // 5. aku-v4.2 report writer
    const reportRes = await this.invokeRole({
      role: "report_writer",
      systemPrompt: "Ти си aku-v4.2 (Report Writer) в ARTEX SECURITY. Сглоби ясен и структуриран финален доклад на български с раздели: Резюме, Находки и рискове, Поправки и мерки, Проверка и следващи стъпки. Не измисляй изпълнени сканирания.",
      userPrompt: [
        `Задача: ${ctx.objective}`,
        `Цел: ${ctx.target}`,
        ctx.reconSummary ? `kraken-x9 резюме:\n${clipText(ctx.reconSummary, 2000)}` : null,
        ctx.reconAnalysis ? `recon-master анализ:\n${clipText(ctx.reconAnalysis, 2200)}` : null,
        ctx.codeFirstAudit ? `code-auditor одит:\n${clipText(ctx.codeFirstAudit, 2200)}` : null,
        ctx.codeSecondReview ? `marauder-coder втори review:\n${clipText(ctx.codeSecondReview, 2200)}` : null,
        ctx.apiSummary ? `dark-mega API/уеб обобщение:\n${clipText(ctx.apiSummary, 2000)}` : null,
        ctx.incidentAssessment ? `ir-commander план и риск:\n${clipText(ctx.incidentAssessment, 2500)}` : null
      ]
        .filter(Boolean)
        .join("\n\n---\n\n")
    });

    ctx.finalReport = reportRes.content;
    trace.push({
      stage: "report_writer",
      role: "report_writer",
      model: reportRes.modelUsed,
      verification: reportRes.verification
    });

    if (typeof this.memory?.remember === "function") {
      await this.memory.remember({
        type: "orchestrator_run",
        objective: ctx.objective,
        target: ctx.target,
        trace: trace.map(t => ({
          stage: t.stage,
          role: t.role,
          model: t.model,
          status: t.verification.status
        })),
        report: clipText(ctx.finalReport, 5000),
        verification: reportRes.verification
      });
    }

    return {
      success: true,
      objective: ctx.objective,
      target: ctx.target,
      reportModel: reportRes.modelUsed,
      verification: reportRes.verification,
      trace,
      outputs: {
        reconSummary: ctx.reconSummary,
        reconAnalysis: ctx.reconAnalysis,
        codeFirstAudit: ctx.codeFirstAudit,
        codeSecondReview: ctx.codeSecondReview,
        apiAudit: ctx.apiAudit,
        apiSummary: ctx.apiSummary,
        incidentAssessment: ctx.incidentAssessment
      },
      finalReport: ctx.finalReport
    };
  }
}
