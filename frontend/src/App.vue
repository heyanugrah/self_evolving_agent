<script setup>
import { computed, onMounted, ref } from "vue";

const prompt = ref("");
const health = ref("checking");
const model = ref("qwen2.5:0.5b");
const isRunning = ref(false);
const response = ref(null);
const errorMessage = ref("");
const history = ref([]);

const examples = [
  "Add 120 and 80",
  "What is 18% of 245?",
  "Convert 72 Fahrenheit to Celsius",
];

const formattedResult = computed(() => {
  const result = response.value?.result;
  return typeof result === "object" && result !== null
    ? JSON.stringify(result, null, 2)
    : String(result ?? "");
});

async function checkHealth() {
  try {
    const res = await fetch("/api/health");
    if (!res.ok) throw new Error("Agent API is unavailable");
    const data = await res.json();
    model.value = data.model;
    health.value = "online";
  } catch {
    health.value = "offline";
  }
}

async function runAgent(query = prompt.value) {
  const cleanedQuery = query.trim();
  if (!cleanedQuery || isRunning.value) return;

  prompt.value = cleanedQuery;
  isRunning.value = true;
  response.value = null;
  errorMessage.value = "";
  const startedAt = performance.now();

  try {
    const res = await fetch("/api/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: cleanedQuery }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "The agent could not complete this request.");

    response.value = data;
    history.value.unshift({
      query: cleanedQuery,
      result: formattedResult.value,
      elapsed: data.elapsed_seconds ?? (performance.now() - startedAt) / 1000,
    });
    history.value = history.value.slice(0, 4);
    health.value = "online";
  } catch (error) {
    errorMessage.value = error.message || "Could not reach the agent API.";
    health.value = "offline";
  } finally {
    isRunning.value = false;
  }
}

onMounted(checkHealth);
</script>

<template>
  <main class="page-shell">
    <header class="topbar">
      <a class="brand" href="#" aria-label="Self-Evolving Agent home">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 32 32" fill="none">
            <path d="M16 4v8m0 8v8M4 16h8m8 0h8M7.5 7.5l5.7 5.7m5.6 5.6 5.7 5.7m0-17-5.7 5.7m-5.6 5.6-5.7 5.7" />
            <circle cx="16" cy="16" r="4.1" />
          </svg>
        </span>
        <span class="brand-copy">
          <strong>EVOLVE</strong>
          <span>AGENT LAB</span>
        </span>
      </a>

      <div class="topbar-right">
        <span class="local-pill"><span class="local-dot"></span> LOCAL-FIRST AI</span>
        <span class="api-status" :class="`is-${health}`">
          <span class="status-dot"></span>
          {{ health === "online" ? "API ONLINE" : health === "checking" ? "CONNECTING" : "API OFFLINE" }}
        </span>
      </div>
    </header>

    <section class="hero">
      <div class="hero-copy">
        <div class="eyebrow"><span class="eyebrow-line"></span> AN AGENT THAT GROWS WITH EVERY TASK</div>
        <h1>It doesn’t just answer.<br /><span>It learns a new tool.</span></h1>
        <p class="hero-description">
          A local-first AI agent that turns a request into a reusable capability —
          then remembers it for next time.
        </p>
        <div class="hero-tags">
          <span><b>01</b> REASON</span>
          <span><b>02</b> CREATE</span>
          <span><b>03</b> REMEMBER</span>
        </div>
      </div>

      <div class="hero-visual" aria-label="Agent learns and reuses tools">
        <div class="orbit orbit-one"></div>
        <div class="orbit orbit-two"></div>
        <div class="orbit orbit-three"></div>
        <div class="orbit-node node-top">PROMPT</div>
        <div class="orbit-node node-left">MEMORY</div>
        <div class="orbit-node node-right">TOOLS</div>
        <div class="core-glow"></div>
        <div class="core">
          <svg viewBox="0 0 44 44" fill="none" aria-hidden="true">
            <path d="M22 5v10m0 14v10M5 22h10m14 0h10M10 10l7 7m10 10 7 7m0-24-7 7m-10 10-7 7" />
            <circle cx="22" cy="22" r="5.5" />
          </svg>
        </div>
        <div class="visual-caption"><span class="caption-pulse"></span> CAPABILITY LOOP ACTIVE</div>
      </div>
    </section>

    <section class="model-strip" aria-label="Technology stack">
      <div class="model-item">
        <span class="stack-icon icon-ollama">O</span>
        <span><small>INFERENCE</small><strong>OLLAMA <i>·</i> {{ model }}</strong></span>
      </div>
      <span class="strip-divider"></span>
      <div class="model-item">
        <span class="stack-icon icon-mcp">M</span>
        <span><small>TOOL PROTOCOL</small><strong>MODEL CONTEXT PROTOCOL</strong></span>
      </div>
      <span class="strip-divider"></span>
      <div class="model-item">
        <span class="stack-icon icon-memory">Q</span>
        <span><small>LONG-TERM MEMORY</small><strong>QDRANT VECTOR STORE</strong></span>
      </div>
      <div class="strip-note"><span class="tiny-shield">◈</span> YOUR MODEL RUNS LOCALLY</div>
    </section>

    <section id="workspace" class="workspace">
      <div class="section-heading">
        <div>
          <div class="eyebrow"><span class="eyebrow-line"></span> LIVE WORKSPACE</div>
          <h2>Put the agent to work<span class="heading-period">.</span></h2>
        </div>
        <div class="workspace-hint"><span class="keyboard-key">↵</span> YOUR TURN TO TEST IT</div>
      </div>

      <div class="workspace-grid">
        <section class="query-card">
          <div class="card-topline">
            <span class="card-kicker"><span class="live-ring"></span> AGENT INPUT</span>
            <span class="card-index">01 / REQUEST</span>
          </div>
          <label class="sr-only" for="agent-query">Describe a task for the agent</label>
          <textarea
            id="agent-query"
            v-model="prompt"
            maxlength="500"
            placeholder="Describe something you want the agent to do..."
            :disabled="isRunning"
            @keydown.ctrl.enter.prevent="runAgent()"
            @keydown.meta.enter.prevent="runAgent()"
          ></textarea>

          <div class="query-footer">
            <span class="input-note">Be specific. The agent will figure out the rest.</span>
            <span class="char-count">{{ prompt.length }} / 500</span>
          </div>

          <div class="example-row">
            <span class="example-label">TRY A PROMPT</span>
            <button
              v-for="example in examples"
              :key="example"
              class="example-chip"
              type="button"
              :disabled="isRunning"
              @click="prompt = example"
            >
              {{ example }}
            </button>
          </div>

          <div class="submit-row">
            <p class="privacy-note"><span>◈</span> Ollama is local; a memory miss uses web search.</p>
            <button class="run-button" type="button" :disabled="isRunning || !prompt.trim()" @click="runAgent()">
              <span v-if="isRunning" class="button-spinner"></span>
              <svg v-else viewBox="0 0 20 20" fill="none" aria-hidden="true">
                <path d="M4 10h11m-5-5 5 5-5 5" />
              </svg>
              {{ isRunning ? "WORKING..." : "RUN AGENT" }}
            </button>
          </div>

          <div v-if="isRunning" class="working-state" role="status">
            <span class="working-bars"><i></i><i></i><i></i></span>
            <span>Checking memory, building the right capability, and running your request...</span>
          </div>

          <div v-if="errorMessage" class="error-card" role="alert">
            <span class="error-mark">!</span>
            <div><strong>Something went wrong</strong><p>{{ errorMessage }}</p></div>
          </div>

          <div v-if="response" class="result-card" aria-live="polite">
            <div class="result-heading">
              <span><span class="result-check">✓</span> AGENT RESULT</span>
              <span class="result-time">{{ response.elapsed_seconds }}s</span>
            </div>
            <div class="result-value">{{ formattedResult }}</div>
            <div class="result-meta">
              <span>REQUEST COMPLETED</span>
              <span>{{ response.model }}</span>
            </div>
          </div>
        </section>

        <aside class="architecture-card">
          <div class="card-topline">
            <span class="card-kicker">UNDER THE HOOD</span>
            <span class="card-index">THE CAPABILITY LOOP</span>
          </div>
          <div class="pipeline">
            <div class="pipeline-step">
              <div class="step-icon step-memory">
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <ellipse cx="12" cy="5.5" rx="7.5" ry="3" />
                  <path d="M4.5 5.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6M4.5 11.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6" />
                </svg>
              </div>
              <div class="step-content">
                <span class="step-number">STEP 01</span>
                <strong>Search memory</strong>
                <p>Qdrant looks for a tool the agent already knows.</p>
              </div>
              <span class="step-state">RECALL</span>
            </div>
            <div class="pipeline-connector"><span></span></div>
            <div class="pipeline-step">
              <div class="step-icon step-reason">
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M12 3v3m0 12v3M3 12h3m12 0h3M5.64 5.64l2.12 2.12m8.48 8.48 2.12 2.12m0-12.72-2.12 2.12m-8.48 8.48-2.12 2.12" />
                  <circle cx="12" cy="12" r="4" />
                </svg>
              </div>
              <div class="step-content">
                <span class="step-number">STEP 02</span>
                <strong>Reason with Ollama</strong>
                <p>The local model interprets the request and its inputs.</p>
              </div>
              <span class="step-state">INFER</span>
            </div>
            <div class="pipeline-connector"><span></span></div>
            <div class="pipeline-step">
              <div class="step-icon step-create">
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M8 5 3.5 12 8 19m8-14 4.5 7-4.5 7m-2.5-16-3 18" />
                </svg>
              </div>
              <div class="step-content">
                <span class="step-number">STEP 03</span>
                <strong>Create or reuse a tool</strong>
                <p>FastMCP registers a new capability when memory misses.</p>
              </div>
              <span class="step-state">ADAPT</span>
            </div>
            <div class="pipeline-connector"><span></span></div>
            <div class="pipeline-step">
              <div class="step-icon step-run">
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="m8 5 11 7-11 7V5Z" />
                </svg>
              </div>
              <div class="step-content">
                <span class="step-number">STEP 04</span>
                <strong>Execute and remember</strong>
                <p>The result comes back; the tool is indexed for later.</p>
              </div>
              <span class="step-state">LEARN</span>
            </div>
          </div>
          <div class="architecture-foot">
            <span class="architecture-pulse"></span>
            <span>ONE REQUEST. A CAPABILITY THAT STICKS.</span>
          </div>
          <p class="security-note">Generated Python runs in-process. Sandbox it before production use.</p>
        </aside>
      </div>
    </section>

    <section v-if="history.length" class="history-section">
      <div class="history-title">
        <div>
          <div class="eyebrow"><span class="eyebrow-line"></span> SESSION ACTIVITY</div>
          <h2>Recent runs<span class="heading-period">.</span></h2>
        </div>
        <span class="history-count">{{ String(history.length).padStart(2, "0") }} RUNS</span>
      </div>
      <div class="history-list">
        <div v-for="(item, index) in history" :key="`${item.query}-${index}`" class="history-item">
          <span class="history-index">{{ String(index + 1).padStart(2, "0") }}</span>
          <span class="history-query">{{ item.query }}</span>
          <span class="history-output">{{ item.result }}</span>
          <span class="history-duration">{{ Number(item.elapsed).toFixed(2) }}s</span>
          <span class="history-success">DONE</span>
        </div>
      </div>
    </section>

    <footer class="footer">
      <a class="footer-brand" href="#"><span class="footer-spark">✳</span> EVOLVE AGENT LAB</a>
      <span>LOCAL MODELS. REUSABLE TOOLS. CONTINUOUS CAPABILITY.</span>
      <span class="footer-version">MCP · OLLAMA · QDRANT</span>
    </footer>
  </main>
</template>
