# Final run (finaldec13): results

Stages with records: {'smoke': 4, 'difficulty': 14, 'main': 500, 'sol_rest': 36, 'ladder': 100, 'claude_smoke': 0, 'claude_t1': 0, 'claude_ms': 0, 'claude_ladder': 0}

Spend (all dec2 runs): {'total': 96.98, 'by_stage': {'smoke': 1.04, 'final_smoke': 0.26, 'final_difficulty': 0.56, 'final_reference': 1.17, 'final_main': 55.68, 'final_sol_rest': 18.44, 'final_ladder': 16.43, 'final_claude_smoke': 3.41}}

## Gate (D-43)
{
 "sol": {
  "best": "hyprej/lean",
  "normative_given_accepted": 0.483,
  "passes_0.8": false
 },
 "qwen": {
  "best": "refine/isabelle",
  "normative_given_accepted": 0.444,
  "passes_0.8": false
 },
 "luna": {
  "best": "dsp/isabelle",
  "normative_given_accepted": 0.458,
  "passes_0.8": false
 }
}

## Difficulty probe (Sol, Lean, zero-shot)
| tier | model | target | technique | n | accepted | score | score_given_accepted | score3 | label_acc | inexpressible | core | convention_dependent | reference_group | normative_group | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | sol | lean | zero_shot | 14 | 0.929 | 0.262 | 0.282 | 0.274 | 0.821 | 0.692 | 0.321 | 0.083 | 0.208 | 0.283 | -0.075 |

## Techniques (cold)
| tier | model | target | technique | n | accepted | score | score_given_accepted | score3 | label_acc | inexpressible | core | convention_dependent | reference_group | normative_group | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | luna | isabelle | bok | 70 | 1.0 | 0.34 | 0.34 | 0.424 | 0.581 | 0.345 | 0.456 | 0.09 | 0.375 | 0.327 | 0.048 |
| T1 | luna | isabelle | cycle | 70 | 1.0 | 0.367 | 0.367 | 0.438 | 0.631 | 0.326 | 0.508 | 0.09 | 0.325 | 0.383 | -0.058 |
| T1 | luna | isabelle | dsp | 70 | 0.743 | 0.357 | 0.481 | 0.39 | 0.543 | 0.218 | 0.38 | 0.225 | 0.425 | 0.33 | 0.095 |
| T1 | luna | isabelle | hyprej | 70 | 1.0 | 0.436 | 0.436 | 0.531 | 0.679 | 0.217 | 0.605 | 0.111 | 0.417 | 0.443 | -0.026 |
| T1 | luna | isabelle | refine | 70 | 1.0 | 0.338 | 0.338 | 0.421 | 0.583 | 0.352 | 0.457 | 0.09 | 0.383 | 0.32 | 0.063 |
| T1 | luna | isabelle | sc | 70 | 1.0 | 0.374 | 0.374 | 0.462 | 0.633 | 0.302 | 0.539 | 0.07 | 0.35 | 0.383 | -0.033 |
| T1 | luna | isabelle | zero_shot | 70 | 0.886 | 0.288 | 0.325 | 0.364 | 0.498 | 0.355 | 0.39 | 0.085 | 0.317 | 0.277 | 0.04 |
| T1 | luna | lean | bok | 70 | 0.929 | 0.296 | 0.319 | 0.361 | 0.674 | 0.333 | 0.417 | 0.053 | 0.271 | 0.307 | -0.036 |
| T1 | luna | lean | cycle | 70 | 0.929 | 0.327 | 0.353 | 0.392 | 0.667 | 0.277 | 0.46 | 0.061 | 0.304 | 0.337 | -0.033 |
| T1 | luna | lean | dsp | 70 | 0.614 | 0.207 | 0.337 | 0.219 | 0.46 | 0.326 | 0.267 | 0.105 | 0.158 | 0.227 | -0.069 |
| T1 | luna | lean | hyprej | 70 | 0.929 | 0.417 | 0.449 | 0.5 | 0.69 | 0.187 | 0.564 | 0.094 | 0.425 | 0.413 | 0.012 |
| T1 | luna | lean | refine | 70 | 0.986 | 0.313 | 0.318 | 0.368 | 0.736 | 0.35 | 0.416 | 0.066 | 0.321 | 0.31 | 0.011 |
| T1 | luna | lean | sc | 70 | 0.929 | 0.362 | 0.39 | 0.417 | 0.681 | 0.262 | 0.49 | 0.082 | 0.317 | 0.38 | -0.063 |
| T1 | luna | lean | zero_shot | 70 | 0.743 | 0.244 | 0.329 | 0.285 | 0.548 | 0.359 | 0.32 | 0.053 | 0.221 | 0.253 | -0.032 |
| T1 | qwen | isabelle | bok | 70 | 0.571 | 0.199 | 0.348 | 0.227 | 0.383 | 0.312 | 0.331 | 0.019 | 0.212 | 0.193 | 0.019 |
| T1 | qwen | isabelle | cycle | 70 | 0.571 | 0.215 | 0.377 | 0.244 | 0.4 | 0.308 | 0.346 | 0.019 | 0.271 | 0.193 | 0.078 |
| T1 | qwen | isabelle | dsp | 70 | 0.257 | 0.107 | 0.417 | 0.145 | 0.174 | 0.194 | 0.153 | 0.025 | 0.142 | 0.093 | 0.049 |
| T1 | qwen | isabelle | hyprej | 70 | 0.571 | 0.213 | 0.373 | 0.251 | 0.383 | 0.3 | 0.352 | 0.019 | 0.254 | 0.197 | 0.057 |
| T1 | qwen | isabelle | refine | 70 | 0.729 | 0.304 | 0.417 | 0.344 | 0.479 | 0.309 | 0.467 | 0.06 | 0.263 | 0.32 | -0.057 |
| T1 | qwen | isabelle | sc | 70 | 0.571 | 0.215 | 0.377 | 0.244 | 0.4 | 0.308 | 0.351 | 0.019 | 0.271 | 0.193 | 0.078 |
| T1 | qwen | isabelle | zero_shot | 70 | 0.271 | 0.09 | 0.333 | 0.098 | 0.164 | 0.377 | 0.155 | 0.004 | 0.067 | 0.1 | -0.033 |
| T1 | qwen | lean | bok | 70 | 0.629 | 0.107 | 0.17 | 0.138 | 0.417 | 0.375 | 0.184 | 0.0 | 0.125 | 0.1 | 0.025 |
| T1 | qwen | lean | cycle | 70 | 0.629 | 0.1 | 0.159 | 0.119 | 0.455 | 0.402 | 0.163 | 0.0 | 0.125 | 0.09 | 0.035 |
| T1 | qwen | lean | dsp | 70 | 0.229 | 0.033 | 0.146 | 0.06 | 0.145 | 0.302 | 0.064 | 0.0 | 0.017 | 0.04 | -0.023 |
| T1 | qwen | lean | hyprej | 70 | 0.629 | 0.119 | 0.189 | 0.176 | 0.393 | 0.337 | 0.22 | 0.0 | 0.133 | 0.113 | 0.02 |
| T1 | qwen | lean | refine | 70 | 0.6 | 0.152 | 0.254 | 0.179 | 0.436 | 0.345 | 0.227 | 0.015 | 0.15 | 0.153 | -0.003 |
| T1 | qwen | lean | sc | 70 | 0.629 | 0.105 | 0.167 | 0.126 | 0.452 | 0.398 | 0.177 | 0.0 | 0.125 | 0.097 | 0.028 |
| T1 | qwen | lean | zero_shot | 70 | 0.286 | 0.024 | 0.083 | 0.033 | 0.188 | 0.425 | 0.05 | 0.0 | 0.042 | 0.017 | 0.025 |
| T1 | sol | isabelle | bok | 28 | 1.0 | 0.22 | 0.22 | 0.262 | 0.815 | 0.542 | 0.34 | 0.02 | 0.271 | 0.2 | 0.071 |
| T1 | sol | isabelle | cycle | 28 | 1.0 | 0.179 | 0.179 | 0.208 | 0.857 | 0.583 | 0.246 | 0.027 | 0.125 | 0.2 | -0.075 |
| T1 | sol | isabelle | dsp | 28 | 0.714 | 0.048 | 0.067 | 0.06 | 0.613 | 0.558 | 0.057 | 0.027 | 0.062 | 0.042 | 0.02 |
| T1 | sol | isabelle | hyprej | 28 | 1.0 | 0.292 | 0.292 | 0.357 | 0.804 | 0.476 | 0.436 | 0.047 | 0.271 | 0.3 | -0.029 |
| T1 | sol | isabelle | refine | 28 | 1.0 | 0.232 | 0.232 | 0.286 | 0.815 | 0.56 | 0.376 | 0.02 | 0.292 | 0.208 | 0.084 |
| T1 | sol | isabelle | sc | 28 | 1.0 | 0.208 | 0.208 | 0.238 | 0.839 | 0.536 | 0.257 | 0.077 | 0.208 | 0.208 | 0.0 |
| T1 | sol | isabelle | zero_shot | 28 | 0.857 | 0.185 | 0.215 | 0.226 | 0.685 | 0.576 | 0.298 | 0.019 | 0.271 | 0.15 | 0.121 |
| T1 | sol | lean | bok | 28 | 1.0 | 0.28 | 0.28 | 0.292 | 0.917 | 0.637 | 0.379 | 0.04 | 0.229 | 0.3 | -0.071 |
| T1 | sol | lean | cycle | 28 | 1.0 | 0.238 | 0.238 | 0.256 | 0.917 | 0.667 | 0.329 | 0.04 | 0.146 | 0.275 | -0.129 |
| T1 | sol | lean | dsp | 28 | 0.929 | 0.298 | 0.321 | 0.298 | 0.821 | 0.481 | 0.386 | 0.13 | 0.188 | 0.342 | -0.154 |
| T1 | sol | lean | hyprej | 28 | 1.0 | 0.411 | 0.411 | 0.429 | 0.905 | 0.47 | 0.55 | 0.133 | 0.229 | 0.483 | -0.254 |
| T1 | sol | lean | refine | 28 | 1.0 | 0.28 | 0.28 | 0.292 | 0.917 | 0.637 | 0.379 | 0.04 | 0.229 | 0.3 | -0.071 |
| T1 | sol | lean | sc | 28 | 1.0 | 0.28 | 0.28 | 0.298 | 0.917 | 0.637 | 0.379 | 0.04 | 0.208 | 0.308 | -0.1 |
| T1 | sol | lean | zero_shot | 28 | 0.964 | 0.28 | 0.29 | 0.292 | 0.881 | 0.623 | 0.379 | 0.04 | 0.229 | 0.3 | -0.071 |
| T3_first20 | luna | isabelle | bok | 5 | 0.8 | 0.087 | 0.117 | 0.118 | 0.163 | 0.617 | 0.0 | 0.0 |  |  |  |
| T3_first20 | luna | isabelle | cycle | 5 | 0.8 | 0.087 | 0.117 | 0.118 | 0.163 | 0.617 | 0.0 | 0.0 |  |  |  |
| T3_first20 | luna | isabelle | dsp | 5 | 0.8 | 0.25 | 0.312 | 0.223 | 0.347 | 0.354 | 0.0 | 0.0 |  |  |  |
| T3_first20 | luna | isabelle | hyprej | 5 | 0.8 | 0.087 | 0.117 | 0.118 | 0.163 | 0.617 | 0.0 | 0.0 |  |  |  |
| T3_first20 | luna | isabelle | refine | 5 | 1.0 | 0.1 | 0.1 | 0.097 | 0.093 | 0.833 |  |  |  |  |  |
| T3_first20 | luna | isabelle | sc | 5 | 0.8 | 0.087 | 0.117 | 0.118 | 0.163 | 0.617 | 0.0 | 0.0 |  |  |  |
| T3_first20 | luna | isabelle | zero_shot | 5 | 0.2 | 0.027 | 0.133 | 0.025 | 0.027 | 0.867 | 0.0 | 0.0 |  |  |  |
| T3_first20 | luna | lean | bok | 5 | 0.8 | 0.048 | 0.06 | 0.044 | 0.217 | 0.842 | 0.0 | 0.0 |  |  |  |
| T3_first20 | luna | lean | cycle | 5 | 0.8 | 0.215 | 0.269 | 0.187 | 0.383 | 0.592 | 0.0 | 0.0 |  |  |  |
| T3_first20 | luna | lean | dsp | 5 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | luna | lean | hyprej | 5 | 0.8 | 0.215 | 0.269 | 0.187 | 0.383 | 0.592 | 0.0 | 0.0 |  |  |  |
| T3_first20 | luna | lean | refine | 5 | 1.0 | 0.05 | 0.05 | 0.044 | 0.268 | 0.821 |  |  |  |  |  |
| T3_first20 | luna | lean | sc | 5 | 0.8 | 0.215 | 0.269 | 0.187 | 0.383 | 0.592 | 0.0 | 0.0 |  |  |  |
| T3_first20 | luna | lean | zero_shot | 5 | 0.4 | 0.013 | 0.033 | 0.011 | 0.107 | 0.833 | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | isabelle | bok | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | isabelle | cycle | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | isabelle | dsp | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | isabelle | hyprej | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | isabelle | refine | 11 | 0.364 | 0.102 | 0.279 | 0.096 | 0.288 | 0.0 | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | isabelle | sc | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | isabelle | zero_shot | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | lean | bok | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | lean | cycle | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | lean | dsp | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | lean | hyprej | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | lean | refine | 11 | 0.182 | 0.0 | 0.0 | 0.0 | 0.134 | 0.033 | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | lean | sc | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | qwen | lean | zero_shot | 11 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_first20 | sol | isabelle | bok | 5 | 0.6 | 0.0 | 0.0 | 0.026 | 0.093 | 0.4 | 0.0 | 0.0 |  |  |  |
| T3_first20 | sol | isabelle | cycle | 5 | 0.6 | 0.0 | 0.0 | 0.026 | 0.093 | 0.4 | 0.0 | 0.0 |  |  |  |
| T3_first20 | sol | isabelle | dsp | 5 | 0.2 | 0.0 | 0.0 | 0.0 | 0.12 | 0.133 | 0.0 | 0.0 |  |  |  |
| T3_first20 | sol | isabelle | hyprej | 5 | 0.6 | 0.0 | 0.0 | 0.026 | 0.093 | 0.4 | 0.0 | 0.0 |  |  |  |
| T3_first20 | sol | isabelle | refine | 5 | 0.8 | 0.033 | 0.044 | 0.058 | 0.267 | 0.289 | 0.0 | 0.0 |  |  |  |
| T3_first20 | sol | isabelle | sc | 5 | 0.6 | 0.0 | 0.0 | 0.026 | 0.093 | 0.4 | 0.0 | 0.0 |  |  |  |
| T3_first20 | sol | isabelle | zero_shot | 5 | 0.4 | 0.0 | 0.0 | 0.026 | 0.093 | 0.0 | 0.0 | 0.0 |  |  |  |
| T3_first20 | sol | lean | bok | 5 | 1.0 | 0.192 | 0.192 | 0.17 | 0.288 | 0.071 |  |  |  |  |  |
| T3_first20 | sol | lean | cycle | 5 | 1.0 | 0.058 | 0.058 | 0.051 | 0.245 | 0.154 |  |  |  |  |  |
| T3_first20 | sol | lean | dsp | 5 | 1.0 | 0.148 | 0.148 | 0.163 | 0.262 | 0.331 |  |  |  |  |  |
| T3_first20 | sol | lean | hyprej | 5 | 1.0 | 0.192 | 0.192 | 0.17 | 0.288 | 0.071 |  |  |  |  |  |
| T3_first20 | sol | lean | refine | 5 | 1.0 | 0.342 | 0.342 | 0.326 | 0.342 | 0.071 |  |  |  |  |  |
| T3_first20 | sol | lean | sc | 5 | 1.0 | 0.192 | 0.192 | 0.17 | 0.272 | 0.154 |  |  |  |  |  |
| T3_first20 | sol | lean | zero_shot | 5 | 0.6 | 0.14 | 0.233 | 0.123 | 0.195 | 0.072 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | isabelle | bok | 18 | 0.833 | 0.19 | 0.228 | 0.172 | 0.344 | 0.5 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | isabelle | cycle | 18 | 0.833 | 0.155 | 0.186 | 0.142 | 0.371 | 0.518 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | isabelle | dsp | 18 | 0.611 | 0.103 | 0.169 | 0.108 | 0.226 | 0.472 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | isabelle | hyprej | 18 | 0.833 | 0.239 | 0.286 | 0.221 | 0.337 | 0.475 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | isabelle | refine | 18 | 1.0 | 0.225 | 0.225 | 0.206 | 0.373 | 0.557 |  |  |  |  |  |
| T3_rest | luna | isabelle | sc | 18 | 0.833 | 0.198 | 0.237 | 0.185 | 0.368 | 0.465 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | isabelle | zero_shot | 18 | 0.556 | 0.141 | 0.254 | 0.123 | 0.22 | 0.493 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | lean | bok | 18 | 0.778 | 0.087 | 0.111 | 0.113 | 0.355 | 0.483 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | lean | cycle | 18 | 0.778 | 0.082 | 0.106 | 0.099 | 0.325 | 0.537 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | lean | dsp | 18 | 0.389 | 0.098 | 0.253 | 0.095 | 0.19 | 0.308 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | lean | hyprej | 18 | 0.778 | 0.124 | 0.159 | 0.149 | 0.35 | 0.488 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | lean | refine | 18 | 0.944 | 0.18 | 0.191 | 0.194 | 0.451 | 0.44 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | lean | sc | 18 | 0.778 | 0.082 | 0.106 | 0.099 | 0.325 | 0.537 | 0.0 | 0.0 |  |  |  |
| T3_rest | luna | lean | zero_shot | 18 | 0.556 | 0.087 | 0.156 | 0.096 | 0.264 | 0.429 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | isabelle | bok | 43 | 0.07 | 0.025 | 0.353 | 0.024 | 0.057 | 0.42 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | isabelle | cycle | 43 | 0.07 | 0.025 | 0.353 | 0.024 | 0.057 | 0.42 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | isabelle | dsp | 43 | 0.023 | 0.009 | 0.375 | 0.009 | 0.02 | 0.5 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | isabelle | hyprej | 43 | 0.07 | 0.025 | 0.353 | 0.024 | 0.057 | 0.42 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | isabelle | refine | 43 | 0.558 | 0.195 | 0.363 | 0.189 | 0.388 | 0.196 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | isabelle | sc | 43 | 0.07 | 0.025 | 0.353 | 0.024 | 0.057 | 0.42 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | isabelle | zero_shot | 43 | 0.047 | 0.019 | 0.404 | 0.018 | 0.034 | 0.38 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | lean | bok | 43 | 0.14 | 0.011 | 0.082 | 0.013 | 0.113 | 0.344 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | lean | cycle | 43 | 0.14 | 0.011 | 0.082 | 0.013 | 0.113 | 0.344 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | lean | dsp | 43 | 0.093 | 0.034 | 0.473 | 0.034 | 0.061 | 0.227 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | lean | hyprej | 43 | 0.14 | 0.011 | 0.082 | 0.013 | 0.113 | 0.344 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | lean | refine | 43 | 0.302 | 0.029 | 0.103 | 0.029 | 0.241 | 0.286 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | lean | sc | 43 | 0.14 | 0.011 | 0.082 | 0.013 | 0.113 | 0.344 | 0.0 | 0.0 |  |  |  |
| T3_rest | qwen | lean | zero_shot | 43 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  |  |  |
| T3_rest | sol | isabelle | bok | 18 | 0.722 | 0.039 | 0.054 | 0.055 | 0.206 | 0.18 | 0.0 | 0.0 |  |  |  |
| T3_rest | sol | isabelle | cycle | 18 | 0.722 | 0.041 | 0.056 | 0.061 | 0.209 | 0.18 | 0.0 | 0.0 |  |  |  |
| T3_rest | sol | isabelle | dsp | 18 | 0.5 | 0.036 | 0.071 | 0.076 | 0.157 | 0.225 | 0.0 | 0.0 |  |  |  |
| T3_rest | sol | isabelle | hyprej | 18 | 0.722 | 0.064 | 0.089 | 0.08 | 0.211 | 0.183 | 0.0 | 0.0 |  |  |  |
| T3_rest | sol | isabelle | refine | 18 | 0.944 | 0.04 | 0.043 | 0.065 | 0.294 | 0.168 | 0.0 | 0.0 |  |  |  |
| T3_rest | sol | isabelle | sc | 18 | 0.722 | 0.041 | 0.056 | 0.061 | 0.209 | 0.18 | 0.0 | 0.0 |  |  |  |
| T3_rest | sol | isabelle | zero_shot | 18 | 0.333 | 0.0 | 0.0 | 0.0 | 0.093 | 0.12 | 0.0 | 0.0 |  |  |  |
| T3_rest | sol | lean | bok | 18 | 1.0 | 0.345 | 0.345 | 0.396 | 0.37 | 0.11 |  |  |  |  |  |
| T3_rest | sol | lean | cycle | 18 | 1.0 | 0.273 | 0.273 | 0.352 | 0.313 | 0.114 |  |  |  |  |  |
| T3_rest | sol | lean | dsp | 18 | 0.722 | 0.191 | 0.264 | 0.233 | 0.21 | 0.176 | 0.0 | 0.0 |  |  |  |
| T3_rest | sol | lean | hyprej | 18 | 1.0 | 0.345 | 0.345 | 0.427 | 0.37 | 0.088 |  |  |  |  |  |
| T3_rest | sol | lean | refine | 18 | 1.0 | 0.328 | 0.328 | 0.309 | 0.364 | 0.141 |  |  |  |  |  |
| T3_rest | sol | lean | sc | 18 | 1.0 | 0.295 | 0.295 | 0.374 | 0.325 | 0.08 |  |  |  |  |  |
| T3_rest | sol | lean | zero_shot | 18 | 0.611 | 0.245 | 0.402 | 0.241 | 0.257 | 0.157 | 0.0 | 0.0 |  |  |  |

## Representation chosen (share of candidates with code)
| tier | model | target | n | string_encoding | opaque_or_axioms | bool_valued | prop_predicates | deep_embedding | shallow_modal | deontic_operators | imports_cslib | imports_logikey | defeasibility_encoded |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | luna | isabelle | 289 | 0.048 | 0.114 | 0.993 | 0.882 | 0.007 | 0.007 | 0.765 | 0.0 | 0.0 | 0.498 |
| T1 | luna | lean | 302 | 0.043 | 0.146 | 0.142 | 0.983 | 0.0 | 0.03 | 0.699 | 0.0 | 0.0 | 0.48 |
| T1 | qwen | isabelle | 392 | 0.151 | 0.538 | 0.934 | 0.434 | 0.003 | 0.36 | 0.768 | 0.0 | 0.0 | 0.589 |
| T1 | qwen | lean | 396 | 0.061 | 0.538 | 0.045 | 0.987 | 0.0 | 0.27 | 0.73 | 0.0 | 0.0 | 0.573 |
| T1 | sol | isabelle | 117 | 0.026 | 0.017 | 0.991 | 0.325 | 0.0 | 0.026 | 0.812 | 0.0 | 0.0 | 0.538 |
| T1 | sol | lean | 127 | 0.016 | 0.016 | 0.008 | 1.0 | 0.0 | 0.016 | 0.661 | 0.0 | 0.0 | 0.504 |
| T3_first20 | luna | isabelle | 25 | 0.0 | 0.16 | 1.0 | 0.96 | 0.0 | 0.04 | 0.76 | 0.0 | 0.0 | 0.84 |
| T3_first20 | luna | lean | 23 | 0.0 | 0.174 | 0.174 | 0.87 | 0.0 | 0.087 | 0.826 | 0.0 | 0.0 | 0.826 |
| T3_first20 | qwen | isabelle | 73 | 0.726 | 0.863 | 0.986 | 0.247 | 0.0 | 0.26 | 0.753 | 0.0 | 0.0 | 0.918 |
| T3_first20 | qwen | lean | 75 | 0.693 | 0.76 | 0.373 | 1.0 | 0.0 | 0.107 | 0.707 | 0.0 | 0.0 | 0.947 |
| T3_first20 | sol | isabelle | 25 | 0.0 | 0.04 | 1.0 | 0.28 | 0.0 | 0.12 | 1.0 | 0.0 | 0.0 | 1.0 |
| T3_first20 | sol | lean | 22 | 0.0 | 0.0 | 0.091 | 1.0 | 0.0 | 0.273 | 0.682 | 0.0 | 0.0 | 1.0 |
| T3_rest | luna | isabelle | 82 | 0.049 | 0.195 | 0.988 | 0.902 | 0.024 | 0.085 | 0.78 | 0.0 | 0.0 | 0.72 |
| T3_rest | luna | lean | 82 | 0.061 | 0.268 | 0.183 | 0.951 | 0.0 | 0.098 | 0.512 | 0.0 | 0.0 | 0.805 |
| T3_rest | qwen | isabelle | 274 | 0.526 | 0.799 | 0.978 | 0.383 | 0.026 | 0.31 | 0.774 | 0.0 | 0.0 | 0.755 |
| T3_rest | qwen | lean | 287 | 0.453 | 0.7 | 0.429 | 0.979 | 0.059 | 0.22 | 0.672 | 0.0 | 0.0 | 0.763 |
| T3_rest | sol | isabelle | 94 | 0.117 | 0.0 | 1.0 | 0.298 | 0.0 | 0.33 | 0.979 | 0.0 | 0.0 | 0.989 |
| T3_rest | sol | lean | 81 | 0.049 | 0.0 | 0.074 | 1.0 | 0.025 | 0.333 | 0.716 | 0.0 | 0.0 | 0.988 |

## Selection signals vs correctness (AUROC; A3-A5)
| tier | model | target | group | n | positives | accepted | sc_centrality | cycle_f1 | judge | accepted_but_any_proved_wrong | accepted_but_score_below_half |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | luna | isabelle | normative | 150 | 6 | 0.528 | 0.809 | 0.76 | 0.487 | 0.303 | 0.662 |
| T1 | luna | isabelle | reference | 60 | 2 | 0.586 | 0.707 | 0.862 | 0.431 | 0.14 | 0.64 |
| T1 | luna | lean | normative | 150 | 5 | 0.634 | 0.532 | 0.593 | 0.663 | 0.234 | 0.631 |
| T1 | luna | lean | reference | 60 | 4 | 0.652 | 0.629 | 0.737 | 0.478 | 0.07 | 0.581 |
| T1 | qwen | isabelle | normative | 150 | 4 | 0.887 | 0.887 | 0.928 | 0.892 | 0.243 | 0.595 |
| T1 | qwen | isabelle | reference | 60 | 1 | 0.839 | 0.915 | 0.678 | 0.72 | 0.1 | 0.6 |
| T1 | qwen | lean | normative | 150 | 0 |  |  |  |  | 0.216 | 0.902 |
| T1 | qwen | lean | reference | 60 | 0 |  |  |  |  | 0.0 | 0.75 |
| T1 | sol | isabelle | normative | 60 | 0 |  |  |  |  | 0.132 | 0.717 |
| T1 | sol | isabelle | reference | 24 | 0 |  |  |  |  | 0.15 | 0.85 |
| T1 | sol | lean | normative | 60 | 2 | 0.5 | 0.302 | 0.353 | 0.819 | 0.133 | 0.617 |
| T1 | sol | lean | reference | 24 | 0 |  |  |  |  | 0.0 | 0.739 |

## Multiplicity (A2)
| tier | model | target | tasks | mean_distinct_claim_vectors | share_with_more_than_one |
|---|---|---|---|---|---|
| T1 | luna | isabelle | 67 | 1.582 | 0.537 |
| T1 | luna | lean | 56 | 1.482 | 0.464 |
| T1 | qwen | isabelle | 13 | 1.308 | 0.231 |
| T1 | qwen | lean | 18 | 0.611 | 0.167 |
| T1 | sol | isabelle | 28 | 0.857 | 0.25 |
| T1 | sol | lean | 28 | 1 | 0.286 |
| T3_first20 | luna | isabelle | 1 | 1 | 0.0 |
| T3_first20 | luna | lean | 2 | 1.5 | 0.5 |
| T3_first20 | sol | lean | 3 | 1 | 0.333 |
| T3_rest | luna | isabelle | 11 | 1.455 | 0.455 |
| T3_rest | luna | lean | 9 | 1.111 | 0.222 |
| T3_rest | sol | isabelle | 7 | 0.429 | 0.143 |
| T3_rest | sol | lean | 11 | 2.091 | 0.818 |

## Aid ladder (Qwen; Claude when run; T1 normative)
| tier | model | target | technique | n | accepted | score | score_given_accepted | score3 | label_acc | inexpressible | core | convention_dependent | reference_group | normative_group | gap |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | qwen | isabelle | library | 50 | 0.06 | 0.013 | 0.222 | 0.013 | 0.053 | 0.333 | 0.022 | 0.0 |  | 0.013 |  |
| T1 | qwen | isabelle | schema | 50 | 0.38 | 0.15 | 0.395 | 0.18 | 0.233 | 0.14 | 0.221 | 0.041 |  | 0.15 |  |
| T1 | qwen | lean | library | 50 | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 | 0.0 |  | 0.0 |  |
| T1 | qwen | lean | schema | 50 | 0.32 | 0.07 | 0.219 | 0.093 | 0.207 | 0.188 | 0.11 | 0.0 |  | 0.07 |  |

## Back-translation + LLM judge vs what is proved (D-57; judge 'approves' at >= 0.8)
| doc | model | target | n | judge_mean | actual_score3 | actual_exact | corr_judge_actual | corr_cycle_f1_actual | approved_share | approved_mostly_wrong | approved_actual_score3 | auroc_judge_good | good_n | claims_n | claims_tuple | corr_captured_actual | all_captured_mostly_wrong | all_captured_n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | all | both | 626 | 0.844 | 0.348 | 0.294 | 0.17 | -0.055 | 0.807 | 0.556 | 0.365 | 0.543 | 137 | 0 | [None, None, None] |  |  | 0 |
| T1 | luna | isabelle | 192 | 0.806 | 0.391 | 0.317 | 0.233 | 0.085 | 0.771 | 0.473 | 0.417 | 0.565 | 46 | 0 | [None, None, None] |  |  | 0 |
| T1 | luna | lean | 154 | 0.819 | 0.39 | 0.339 | 0.275 | 0.083 | 0.792 | 0.475 | 0.425 | 0.553 | 35 | 0 | [None, None, None] |  |  | 0 |
| T1 | qwen | isabelle | 57 | 0.915 | 0.478 | 0.417 | 0.067 | 0.127 | 0.912 | 0.5 | 0.492 | 0.568 | 24 | 0 | [None, None, None] |  |  | 0 |
| T1 | qwen | lean | 67 | 0.868 | 0.219 | 0.157 | 0.128 | -0.033 | 0.866 | 0.741 | 0.224 | 0.61 | 13 | 0 | [None, None, None] |  |  | 0 |
| T1 | sol | isabelle | 73 | 0.9 | 0.233 | 0.194 | -0.021 | -0.345 | 0.849 | 0.726 | 0.228 | 0.521 | 9 | 0 | [None, None, None] |  |  | 0 |
| T1 | sol | lean | 83 | 0.86 | 0.285 | 0.271 | 0.079 | -0.345 | 0.759 | 0.619 | 0.288 | 0.384 | 10 | 0 | [None, None, None] |  |  | 0 |

## Majority-vote calibration (T1)
```
{
 "situations": 410,
 "majority_coverage": 0.722,
 "majority_accuracy_where_majority": 0.662,
 "voter_accuracy": {
  "llama": 0.595,
  "mistral": 0.434,
  "nemotron": 0.824,
  "cohere": 0.433,
  "granite": 0.554
 },
 "best_single_voter": [
  "nemotron",
  0.824
 ],
 "by_gold_label": {
  "obligatory": {
   "precision": 0.904,
   "recall": 0.904
  },
  "undetermined": {
   "precision": 1.0,
   "recall": 0.235
  },
  "permitted": {
   "precision": 0.207,
   "recall": 0.773
  },
  "forbidden": {
   "precision": 0.771,
   "recall": 0.871
  },
  "conflicting": {
   "precision": 0.0,
   "recall": null
  }
 },
 "three_way": {
  "majority_coverage": 0.802,
  "majority_accuracy_where_majority": 0.842,
  "voter_accuracy": {
   "llama": 0.778,
   "mistral": 0.66,
   "nemotron": 0.96,
   "cohere": 0.655,
   "granite": 0.796
  }
 }
}
```

## T3 voted reference
```
{
 "chunks": 54,
 "docs": {
  "cc": 23,
  "ms": 31
 },
 "units": 727,
 "non_verbatim_dropped": 47,
 "situations": 755,
 "situation_majority_rate": 0.71,
 "reference_label_distribution": {
  "forbidden": 160,
  "obligatory": 88,
  "conflicting": 1,
  "permitted": 283,
  "weighed_permitted": 3,
  "weighed_obligatory": 1
 },
 "unit_field_majority_rate": {
  "force": 0.518,
  "grade": 0.516,
  "modal_flavour": 0.534,
  "scope": 0.342,
  "temporal_type": 0.458,
  "permission_kind": 0.592,
  "defeater_kind": 0.805,
  "hohfeld": 0.532
 },
 "regex_force_conflict_rate": 0.23
}
```

## By phenomenon (T1)
| model | target | technique | phenomenon | n | score |
|---|---|---|---|---|---|
| luna | isabelle | bok | closure | 5 | 0.233 |
| luna | isabelle | bok | conditional | 5 | 0.133 |
| luna | isabelle | bok | ctd | 5 | 0.333 |
| luna | isabelle | bok | epistemic_threshold | 5 | 0.367 |
| luna | isabelle | bok | exception_distant | 5 | 0.433 |
| luna | isabelle | bok | exception_local | 5 | 0.3 |
| luna | isabelle | bok | graded | 5 | 0.5 |
| luna | isabelle | bok | lex_specialis | 5 | 0.5 |
| luna | isabelle | bok | maintenance | 5 | 0.033 |
| luna | isabelle | bok | plain | 5 | 0.4 |
| luna | isabelle | bok | priority_explicit | 5 | 0.667 |
| luna | isabelle | bok | priority_implicit | 5 | 0.567 |
| luna | isabelle | bok | reparation_chain | 5 | 0.133 |
| luna | isabelle | bok | undercutter | 5 | 0.167 |
| luna | isabelle | cycle | closure | 5 | 0.167 |
| luna | isabelle | cycle | conditional | 5 | 0.167 |
| luna | isabelle | cycle | ctd | 5 | 0.467 |
| luna | isabelle | cycle | epistemic_threshold | 5 | 0.4 |
| luna | isabelle | cycle | exception_distant | 5 | 0.5 |
| luna | isabelle | cycle | exception_local | 5 | 0.167 |
| luna | isabelle | cycle | graded | 5 | 0.433 |
| luna | isabelle | cycle | lex_specialis | 5 | 0.767 |
| luna | isabelle | cycle | maintenance | 5 | 0.067 |
| luna | isabelle | cycle | plain | 5 | 0.3 |
| luna | isabelle | cycle | priority_explicit | 5 | 0.667 |
| luna | isabelle | cycle | priority_implicit | 5 | 0.567 |
| luna | isabelle | cycle | reparation_chain | 5 | 0.2 |
| luna | isabelle | cycle | undercutter | 5 | 0.267 |
| luna | isabelle | dsp | closure | 5 | 0.633 |
| luna | isabelle | dsp | conditional | 5 | 0.067 |
| luna | isabelle | dsp | ctd | 5 | 0.5 |
| luna | isabelle | dsp | epistemic_threshold | 5 | 0.333 |
| luna | isabelle | dsp | exception_distant | 5 | 0.667 |
| luna | isabelle | dsp | exception_local | 5 | 0.367 |
| luna | isabelle | dsp | graded | 5 | 0.233 |
| luna | isabelle | dsp | lex_specialis | 5 | 0.2 |
| luna | isabelle | dsp | maintenance | 5 | 0.0 |
| luna | isabelle | dsp | plain | 5 | 0.5 |
| luna | isabelle | dsp | priority_explicit | 5 | 0.767 |
| luna | isabelle | dsp | priority_implicit | 5 | 0.3 |
| luna | isabelle | dsp | reparation_chain | 5 | 0.267 |
| luna | isabelle | dsp | undercutter | 5 | 0.167 |
| luna | isabelle | hyprej | closure | 5 | 0.467 |
| luna | isabelle | hyprej | conditional | 5 | 0.2 |
| luna | isabelle | hyprej | ctd | 5 | 0.4 |
| luna | isabelle | hyprej | epistemic_threshold | 5 | 0.533 |
| luna | isabelle | hyprej | exception_distant | 5 | 0.433 |
| luna | isabelle | hyprej | exception_local | 5 | 0.3 |
| luna | isabelle | hyprej | graded | 5 | 0.533 |
| luna | isabelle | hyprej | lex_specialis | 5 | 0.733 |
| luna | isabelle | hyprej | maintenance | 5 | 0.233 |
| luna | isabelle | hyprej | plain | 5 | 0.5 |
| luna | isabelle | hyprej | priority_explicit | 5 | 0.667 |
| luna | isabelle | hyprej | priority_implicit | 5 | 0.7 |
| luna | isabelle | hyprej | reparation_chain | 5 | 0.133 |
| luna | isabelle | hyprej | undercutter | 5 | 0.267 |
| luna | isabelle | refine | closure | 5 | 0.233 |
| luna | isabelle | refine | conditional | 5 | 0.133 |
| luna | isabelle | refine | ctd | 5 | 0.333 |
| luna | isabelle | refine | epistemic_threshold | 5 | 0.367 |
| luna | isabelle | refine | exception_distant | 5 | 0.433 |
| luna | isabelle | refine | exception_local | 5 | 0.3 |
| luna | isabelle | refine | graded | 5 | 0.533 |
| luna | isabelle | refine | lex_specialis | 5 | 0.533 |
| luna | isabelle | refine | maintenance | 5 | 0.033 |
| luna | isabelle | refine | plain | 5 | 0.4 |
| luna | isabelle | refine | priority_explicit | 5 | 0.7 |
| luna | isabelle | refine | priority_implicit | 5 | 0.4 |
| luna | isabelle | refine | reparation_chain | 5 | 0.133 |
| luna | isabelle | refine | undercutter | 5 | 0.2 |
| luna | isabelle | sc | closure | 5 | 0.133 |
| luna | isabelle | sc | conditional | 5 | 0.167 |
| luna | isabelle | sc | ctd | 5 | 0.367 |
| luna | isabelle | sc | epistemic_threshold | 5 | 0.4 |
| luna | isabelle | sc | exception_distant | 5 | 0.533 |
| luna | isabelle | sc | exception_local | 5 | 0.167 |
| luna | isabelle | sc | graded | 5 | 0.5 |
| luna | isabelle | sc | lex_specialis | 5 | 0.767 |
| luna | isabelle | sc | maintenance | 5 | 0.2 |
| luna | isabelle | sc | plain | 5 | 0.4 |
| luna | isabelle | sc | priority_explicit | 5 | 0.667 |
| luna | isabelle | sc | priority_implicit | 5 | 0.567 |
| luna | isabelle | sc | reparation_chain | 5 | 0.067 |
| luna | isabelle | sc | undercutter | 5 | 0.3 |
| luna | isabelle | zero_shot | closure | 5 | 0.233 |
| luna | isabelle | zero_shot | conditional | 5 | 0.067 |
| luna | isabelle | zero_shot | ctd | 5 | 0.333 |
| luna | isabelle | zero_shot | epistemic_threshold | 5 | 0.367 |
| luna | isabelle | zero_shot | exception_distant | 5 | 0.433 |
| luna | isabelle | zero_shot | exception_local | 5 | 0.3 |
| luna | isabelle | zero_shot | graded | 5 | 0.367 |
| luna | isabelle | zero_shot | lex_specialis | 5 | 0.333 |
| luna | isabelle | zero_shot | maintenance | 5 | 0.033 |
| luna | isabelle | zero_shot | plain | 5 | 0.4 |
| luna | isabelle | zero_shot | priority_explicit | 5 | 0.5 |
| luna | isabelle | zero_shot | priority_implicit | 5 | 0.4 |
| luna | isabelle | zero_shot | reparation_chain | 5 | 0.133 |
| luna | isabelle | zero_shot | undercutter | 5 | 0.133 |
| luna | lean | bok | closure | 5 | 0.333 |
| luna | lean | bok | conditional | 5 | 0.1 |
| luna | lean | bok | ctd | 5 | 0.2 |
| luna | lean | bok | epistemic_threshold | 5 | 0.3 |
| luna | lean | bok | exception_distant | 5 | 0.167 |
| luna | lean | bok | exception_local | 5 | 0.1 |
| luna | lean | bok | graded | 5 | 0.4 |
| luna | lean | bok | lex_specialis | 5 | 0.633 |
| luna | lean | bok | maintenance | 5 | 0.133 |
| luna | lean | bok | plain | 5 | 0.35 |
| luna | lean | bok | priority_explicit | 5 | 0.533 |
| luna | lean | bok | priority_implicit | 5 | 0.433 |
| luna | lean | bok | reparation_chain | 5 | 0.233 |
| luna | lean | bok | undercutter | 5 | 0.233 |
| luna | lean | cycle | closure | 5 | 0.567 |
| luna | lean | cycle | conditional | 5 | 0.1 |
| luna | lean | cycle | ctd | 5 | 0.1 |
| luna | lean | cycle | epistemic_threshold | 5 | 0.6 |
| luna | lean | cycle | exception_distant | 5 | 0.233 |
| luna | lean | cycle | exception_local | 5 | 0.1 |
| luna | lean | cycle | graded | 5 | 0.533 |
| luna | lean | cycle | lex_specialis | 5 | 0.467 |
| luna | lean | cycle | maintenance | 5 | 0.133 |
| luna | lean | cycle | plain | 5 | 0.55 |
| luna | lean | cycle | priority_explicit | 5 | 0.467 |
| luna | lean | cycle | priority_implicit | 5 | 0.333 |
| luna | lean | cycle | reparation_chain | 5 | 0.233 |
| luna | lean | cycle | undercutter | 5 | 0.167 |
| luna | lean | dsp | closure | 5 | 0.333 |
| luna | lean | dsp | conditional | 5 | 0.033 |
| luna | lean | dsp | ctd | 5 | 0.233 |
| luna | lean | dsp | epistemic_threshold | 5 | 0.3 |
| luna | lean | dsp | exception_distant | 5 | 0.4 |
| luna | lean | dsp | exception_local | 5 | 0.067 |
| luna | lean | dsp | graded | 5 | 0.333 |
| luna | lean | dsp | lex_specialis | 5 | 0.033 |
| luna | lean | dsp | maintenance | 5 | 0.0 |
| luna | lean | dsp | plain | 5 | 0.1 |
| luna | lean | dsp | priority_explicit | 5 | 0.433 |
| luna | lean | dsp | priority_implicit | 5 | 0.167 |
| luna | lean | dsp | reparation_chain | 5 | 0.333 |
| luna | lean | dsp | undercutter | 5 | 0.133 |
| luna | lean | hyprej | closure | 5 | 0.633 |
| luna | lean | hyprej | conditional | 5 | 0.1 |
| luna | lean | hyprej | ctd | 5 | 0.367 |
| luna | lean | hyprej | epistemic_threshold | 5 | 0.6 |
| luna | lean | hyprej | exception_distant | 5 | 0.233 |
| luna | lean | hyprej | exception_local | 5 | 0.1 |
| luna | lean | hyprej | graded | 5 | 0.467 |
| luna | lean | hyprej | lex_specialis | 5 | 0.7 |
| luna | lean | hyprej | maintenance | 5 | 0.167 |
| luna | lean | hyprej | plain | 5 | 0.8 |
| luna | lean | hyprej | priority_explicit | 5 | 0.7 |
| luna | lean | hyprej | priority_implicit | 5 | 0.433 |
| luna | lean | hyprej | reparation_chain | 5 | 0.3 |
| luna | lean | hyprej | undercutter | 5 | 0.233 |
| luna | lean | refine | closure | 5 | 0.333 |
| luna | lean | refine | conditional | 5 | 0.133 |
| luna | lean | refine | ctd | 5 | 0.2 |
| luna | lean | refine | epistemic_threshold | 5 | 0.167 |
| luna | lean | refine | exception_distant | 5 | 0.2 |
| luna | lean | refine | exception_local | 5 | 0.1 |
| luna | lean | refine | graded | 5 | 0.533 |
| luna | lean | refine | lex_specialis | 5 | 0.633 |
| luna | lean | refine | maintenance | 5 | 0.133 |
| luna | lean | refine | plain | 5 | 0.35 |
| luna | lean | refine | priority_explicit | 5 | 0.7 |
| luna | lean | refine | priority_implicit | 5 | 0.5 |
| luna | lean | refine | reparation_chain | 5 | 0.233 |
| luna | lean | refine | undercutter | 5 | 0.167 |
| luna | lean | sc | closure | 5 | 0.567 |
| luna | lean | sc | conditional | 5 | 0.1 |
| luna | lean | sc | ctd | 5 | 0.2 |
| luna | lean | sc | epistemic_threshold | 5 | 0.6 |
| luna | lean | sc | exception_distant | 5 | 0.233 |
| luna | lean | sc | exception_local | 5 | 0.133 |
| luna | lean | sc | graded | 5 | 0.533 |
| luna | lean | sc | lex_specialis | 5 | 0.633 |
| luna | lean | sc | maintenance | 5 | 0.133 |
| luna | lean | sc | plain | 5 | 0.5 |
| luna | lean | sc | priority_explicit | 5 | 0.533 |
| luna | lean | sc | priority_implicit | 5 | 0.433 |
| luna | lean | sc | reparation_chain | 5 | 0.233 |
| luna | lean | sc | undercutter | 5 | 0.233 |
| luna | lean | zero_shot | closure | 5 | 0.333 |
| luna | lean | zero_shot | conditional | 5 | 0.1 |
| luna | lean | zero_shot | ctd | 5 | 0.2 |
| luna | lean | zero_shot | epistemic_threshold | 5 | 0.167 |
| luna | lean | zero_shot | exception_distant | 5 | 0.1 |
| luna | lean | zero_shot | exception_local | 5 | 0.033 |
| luna | lean | zero_shot | graded | 5 | 0.4 |
| luna | lean | zero_shot | lex_specialis | 5 | 0.633 |
| luna | lean | zero_shot | maintenance | 5 | 0.133 |
| luna | lean | zero_shot | plain | 5 | 0.35 |
| luna | lean | zero_shot | priority_explicit | 5 | 0.4 |
| luna | lean | zero_shot | priority_implicit | 5 | 0.233 |
| luna | lean | zero_shot | reparation_chain | 5 | 0.233 |
| luna | lean | zero_shot | undercutter | 5 | 0.1 |
| qwen | isabelle | bok | closure | 5 | 0.367 |
| qwen | isabelle | bok | conditional | 5 | 0.167 |
| qwen | isabelle | bok | ctd | 5 | 0.0 |
| qwen | isabelle | bok | epistemic_threshold | 5 | 0.2 |
| qwen | isabelle | bok | exception_distant | 5 | 0.1 |
| qwen | isabelle | bok | exception_local | 5 | 0.1 |
| qwen | isabelle | bok | graded | 5 | 0.533 |
| qwen | isabelle | bok | lex_specialis | 5 | 0.2 |
| qwen | isabelle | bok | maintenance | 5 | 0.033 |
| qwen | isabelle | bok | plain | 5 | 0.35 |
| qwen | isabelle | bok | priority_explicit | 5 | 0.233 |
| qwen | isabelle | bok | priority_implicit | 5 | 0.133 |
| qwen | isabelle | bok | reparation_chain | 5 | 0.133 |
| qwen | isabelle | bok | undercutter | 5 | 0.233 |
| qwen | isabelle | cycle | closure | 5 | 0.367 |
| qwen | isabelle | cycle | conditional | 5 | 0.133 |
| qwen | isabelle | cycle | ctd | 5 | 0.0 |
| qwen | isabelle | cycle | epistemic_threshold | 5 | 0.2 |
| qwen | isabelle | cycle | exception_distant | 5 | 0.1 |
| qwen | isabelle | cycle | exception_local | 5 | 0.1 |
| qwen | isabelle | cycle | graded | 5 | 0.533 |
| qwen | isabelle | cycle | lex_specialis | 5 | 0.2 |
| qwen | isabelle | cycle | maintenance | 5 | 0.033 |
| qwen | isabelle | cycle | plain | 5 | 0.35 |
| qwen | isabelle | cycle | priority_explicit | 5 | 0.5 |
| qwen | isabelle | cycle | priority_implicit | 5 | 0.133 |
| qwen | isabelle | cycle | reparation_chain | 5 | 0.133 |
| qwen | isabelle | cycle | undercutter | 5 | 0.233 |
| qwen | isabelle | dsp | closure | 5 | 0.2 |
| qwen | isabelle | dsp | conditional | 5 | 0.167 |
| qwen | isabelle | dsp | ctd | 5 | 0.033 |
| qwen | isabelle | dsp | epistemic_threshold | 5 | 0.133 |
| qwen | isabelle | dsp | exception_distant | 5 | 0.033 |
| qwen | isabelle | dsp | exception_local | 5 | 0.067 |
| qwen | isabelle | dsp | graded | 5 | 0.0 |
| qwen | isabelle | dsp | lex_specialis | 5 | 0.167 |
| qwen | isabelle | dsp | maintenance | 5 | 0.0 |
| qwen | isabelle | dsp | plain | 5 | 0.0 |
| qwen | isabelle | dsp | priority_explicit | 5 | 0.333 |
| qwen | isabelle | dsp | priority_implicit | 5 | 0.267 |
| qwen | isabelle | dsp | reparation_chain | 5 | 0.033 |
| qwen | isabelle | dsp | undercutter | 5 | 0.067 |
| qwen | isabelle | hyprej | closure | 5 | 0.367 |
| qwen | isabelle | hyprej | conditional | 5 | 0.167 |
| qwen | isabelle | hyprej | ctd | 5 | 0.0 |
| qwen | isabelle | hyprej | epistemic_threshold | 5 | 0.2 |
| qwen | isabelle | hyprej | exception_distant | 5 | 0.1 |
| qwen | isabelle | hyprej | exception_local | 5 | 0.1 |
| qwen | isabelle | hyprej | graded | 5 | 0.533 |
| qwen | isabelle | hyprej | lex_specialis | 5 | 0.2 |
| qwen | isabelle | hyprej | maintenance | 5 | 0.033 |
| qwen | isabelle | hyprej | plain | 5 | 0.35 |
| qwen | isabelle | hyprej | priority_explicit | 5 | 0.4 |
| qwen | isabelle | hyprej | priority_implicit | 5 | 0.133 |
| qwen | isabelle | hyprej | reparation_chain | 5 | 0.167 |
| qwen | isabelle | hyprej | undercutter | 5 | 0.233 |
| qwen | isabelle | refine | closure | 5 | 0.867 |
| qwen | isabelle | refine | conditional | 5 | 0.2 |
| qwen | isabelle | refine | ctd | 5 | 0.1 |
| qwen | isabelle | refine | epistemic_threshold | 5 | 0.5 |
| qwen | isabelle | refine | exception_distant | 5 | 0.233 |
| qwen | isabelle | refine | exception_local | 5 | 0.133 |
| qwen | isabelle | refine | graded | 5 | 0.5 |
| qwen | isabelle | refine | lex_specialis | 5 | 0.2 |
| qwen | isabelle | refine | maintenance | 5 | 0.0 |
| qwen | isabelle | refine | plain | 5 | 0.15 |
| qwen | isabelle | refine | priority_explicit | 5 | 0.567 |
| qwen | isabelle | refine | priority_implicit | 5 | 0.5 |
| qwen | isabelle | refine | reparation_chain | 5 | 0.133 |
| qwen | isabelle | refine | undercutter | 5 | 0.167 |
| qwen | isabelle | sc | closure | 5 | 0.367 |
| qwen | isabelle | sc | conditional | 5 | 0.167 |
| qwen | isabelle | sc | ctd | 5 | 0.0 |
| qwen | isabelle | sc | epistemic_threshold | 5 | 0.2 |
| qwen | isabelle | sc | exception_distant | 5 | 0.1 |
| qwen | isabelle | sc | exception_local | 5 | 0.1 |
| qwen | isabelle | sc | graded | 5 | 0.533 |
| qwen | isabelle | sc | lex_specialis | 5 | 0.2 |
| qwen | isabelle | sc | maintenance | 5 | 0.033 |
| qwen | isabelle | sc | plain | 5 | 0.35 |
| qwen | isabelle | sc | priority_explicit | 5 | 0.467 |
| qwen | isabelle | sc | priority_implicit | 5 | 0.133 |
| qwen | isabelle | sc | reparation_chain | 5 | 0.133 |
| qwen | isabelle | sc | undercutter | 5 | 0.233 |
| qwen | isabelle | zero_shot | closure | 5 | 0.1 |
| qwen | isabelle | zero_shot | conditional | 5 | 0.133 |
| qwen | isabelle | zero_shot | ctd | 5 | 0.0 |
| qwen | isabelle | zero_shot | epistemic_threshold | 5 | 0.2 |
| qwen | isabelle | zero_shot | exception_distant | 5 | 0.067 |
| qwen | isabelle | zero_shot | exception_local | 5 | 0.067 |
| qwen | isabelle | zero_shot | graded | 5 | 0.367 |
| qwen | isabelle | zero_shot | lex_specialis | 5 | 0.2 |
| qwen | isabelle | zero_shot | maintenance | 5 | 0.0 |
| qwen | isabelle | zero_shot | plain | 5 | 0.0 |
| qwen | isabelle | zero_shot | priority_explicit | 5 | 0.067 |
| qwen | isabelle | zero_shot | priority_implicit | 5 | 0.0 |
| qwen | isabelle | zero_shot | reparation_chain | 5 | 0.0 |
| qwen | isabelle | zero_shot | undercutter | 5 | 0.067 |
| qwen | lean | bok | closure | 5 | 0.1 |
| qwen | lean | bok | conditional | 5 | 0.0 |
| qwen | lean | bok | ctd | 5 | 0.0 |
| qwen | lean | bok | epistemic_threshold | 5 | 0.0 |
| qwen | lean | bok | exception_distant | 5 | 0.133 |
| qwen | lean | bok | exception_local | 5 | 0.0 |
| qwen | lean | bok | graded | 5 | 0.3 |
| qwen | lean | bok | lex_specialis | 5 | 0.0 |
| qwen | lean | bok | maintenance | 5 | 0.067 |
| qwen | lean | bok | plain | 5 | 0.0 |
| qwen | lean | bok | priority_explicit | 5 | 0.5 |
| qwen | lean | bok | priority_implicit | 5 | 0.267 |
| qwen | lean | bok | reparation_chain | 5 | 0.067 |
| qwen | lean | bok | undercutter | 5 | 0.067 |
| qwen | lean | cycle | closure | 5 | 0.1 |
| qwen | lean | cycle | conditional | 5 | 0.0 |
| qwen | lean | cycle | ctd | 5 | 0.0 |
| qwen | lean | cycle | epistemic_threshold | 5 | 0.0 |
| qwen | lean | cycle | exception_distant | 5 | 0.033 |
| qwen | lean | cycle | exception_local | 5 | 0.0 |
| qwen | lean | cycle | graded | 5 | 0.3 |
| qwen | lean | cycle | lex_specialis | 5 | 0.0 |
| qwen | lean | cycle | maintenance | 5 | 0.067 |
| qwen | lean | cycle | plain | 5 | 0.0 |
| qwen | lean | cycle | priority_explicit | 5 | 0.5 |
| qwen | lean | cycle | priority_implicit | 5 | 0.267 |
| qwen | lean | cycle | reparation_chain | 5 | 0.067 |
| qwen | lean | cycle | undercutter | 5 | 0.067 |
| qwen | lean | dsp | closure | 5 | 0.033 |
| qwen | lean | dsp | conditional | 5 | 0.067 |
| qwen | lean | dsp | ctd | 5 | 0.0 |
| qwen | lean | dsp | epistemic_threshold | 5 | 0.0 |
| qwen | lean | dsp | exception_distant | 5 | 0.0 |
| qwen | lean | dsp | exception_local | 5 | 0.0 |
| qwen | lean | dsp | graded | 5 | 0.0 |
| qwen | lean | dsp | lex_specialis | 5 | 0.2 |
| qwen | lean | dsp | maintenance | 5 | 0.0 |
| qwen | lean | dsp | plain | 5 | 0.0 |
| qwen | lean | dsp | priority_explicit | 5 | 0.0 |
| qwen | lean | dsp | priority_implicit | 5 | 0.0 |
| qwen | lean | dsp | reparation_chain | 5 | 0.0 |
| qwen | lean | dsp | undercutter | 5 | 0.167 |
| qwen | lean | hyprej | closure | 5 | 0.1 |
| qwen | lean | hyprej | conditional | 5 | 0.0 |
| qwen | lean | hyprej | ctd | 5 | 0.033 |
| qwen | lean | hyprej | epistemic_threshold | 5 | 0.0 |
| qwen | lean | hyprej | exception_distant | 5 | 0.2 |
| qwen | lean | hyprej | exception_local | 5 | 0.033 |
| qwen | lean | hyprej | graded | 5 | 0.3 |
| qwen | lean | hyprej | lex_specialis | 5 | 0.0 |
| qwen | lean | hyprej | maintenance | 5 | 0.067 |
| qwen | lean | hyprej | plain | 5 | 0.0 |
| qwen | lean | hyprej | priority_explicit | 5 | 0.5 |
| qwen | lean | hyprej | priority_implicit | 5 | 0.267 |
| qwen | lean | hyprej | reparation_chain | 5 | 0.1 |
| qwen | lean | hyprej | undercutter | 5 | 0.067 |
| qwen | lean | refine | closure | 5 | 0.3 |
| qwen | lean | refine | conditional | 5 | 0.0 |
| qwen | lean | refine | ctd | 5 | 0.0 |
| qwen | lean | refine | epistemic_threshold | 5 | 0.0 |
| qwen | lean | refine | exception_distant | 5 | 0.133 |
| qwen | lean | refine | exception_local | 5 | 0.0 |
| qwen | lean | refine | graded | 5 | 0.167 |
| qwen | lean | refine | lex_specialis | 5 | 0.433 |
| qwen | lean | refine | maintenance | 5 | 0.0 |
| qwen | lean | refine | plain | 5 | 0.1 |
| qwen | lean | refine | priority_explicit | 5 | 0.5 |
| qwen | lean | refine | priority_implicit | 5 | 0.267 |
| qwen | lean | refine | reparation_chain | 5 | 0.067 |
| qwen | lean | refine | undercutter | 5 | 0.167 |
| qwen | lean | sc | closure | 5 | 0.1 |
| qwen | lean | sc | conditional | 5 | 0.0 |
| qwen | lean | sc | ctd | 5 | 0.0 |
| qwen | lean | sc | epistemic_threshold | 5 | 0.0 |
| qwen | lean | sc | exception_distant | 5 | 0.1 |
| qwen | lean | sc | exception_local | 5 | 0.0 |
| qwen | lean | sc | graded | 5 | 0.3 |
| qwen | lean | sc | lex_specialis | 5 | 0.0 |
| qwen | lean | sc | maintenance | 5 | 0.067 |
| qwen | lean | sc | plain | 5 | 0.0 |
| qwen | lean | sc | priority_explicit | 5 | 0.5 |
| qwen | lean | sc | priority_implicit | 5 | 0.267 |
| qwen | lean | sc | reparation_chain | 5 | 0.067 |
| qwen | lean | sc | undercutter | 5 | 0.067 |
| qwen | lean | zero_shot | closure | 5 | 0.033 |
| qwen | lean | zero_shot | conditional | 5 | 0.0 |
| qwen | lean | zero_shot | ctd | 5 | 0.0 |
| qwen | lean | zero_shot | epistemic_threshold | 5 | 0.0 |
| qwen | lean | zero_shot | exception_distant | 5 | 0.067 |
| qwen | lean | zero_shot | exception_local | 5 | 0.0 |
| qwen | lean | zero_shot | graded | 5 | 0.0 |
| qwen | lean | zero_shot | lex_specialis | 5 | 0.0 |
| qwen | lean | zero_shot | maintenance | 5 | 0.0 |
| qwen | lean | zero_shot | plain | 5 | 0.0 |
| qwen | lean | zero_shot | priority_explicit | 5 | 0.167 |
| qwen | lean | zero_shot | priority_implicit | 5 | 0.0 |
| qwen | lean | zero_shot | reparation_chain | 5 | 0.0 |
| qwen | lean | zero_shot | undercutter | 5 | 0.067 |
| sol | isabelle | bok | closure | 2 | 0.0 |
| sol | isabelle | bok | conditional | 2 | 0.0 |
| sol | isabelle | bok | ctd | 2 | 0.0 |
| sol | isabelle | bok | epistemic_threshold | 2 | 0.0 |
| sol | isabelle | bok | exception_distant | 2 | 0.0 |
| sol | isabelle | bok | exception_local | 2 | 0.25 |
| sol | isabelle | bok | graded | 2 | 0.75 |
| sol | isabelle | bok | lex_specialis | 2 | 0.083 |
| sol | isabelle | bok | maintenance | 2 | 0.25 |
| sol | isabelle | bok | plain | 2 | 0.0 |
| sol | isabelle | bok | priority_explicit | 2 | 0.833 |
| sol | isabelle | bok | priority_implicit | 2 | 0.333 |
| sol | isabelle | bok | reparation_chain | 2 | 0.333 |
| sol | isabelle | bok | undercutter | 2 | 0.25 |
| sol | isabelle | cycle | closure | 2 | 0.0 |
| sol | isabelle | cycle | conditional | 2 | 0.0 |
| sol | isabelle | cycle | ctd | 2 | 0.333 |
| sol | isabelle | cycle | epistemic_threshold | 2 | 0.0 |
| sol | isabelle | cycle | exception_distant | 2 | 0.0 |
| sol | isabelle | cycle | exception_local | 2 | 0.083 |
| sol | isabelle | cycle | graded | 2 | 0.833 |
| sol | isabelle | cycle | lex_specialis | 2 | 0.0 |
| sol | isabelle | cycle | maintenance | 2 | 0.083 |
| sol | isabelle | cycle | plain | 2 | 0.0 |
| sol | isabelle | cycle | priority_explicit | 2 | 0.417 |
| sol | isabelle | cycle | priority_implicit | 2 | 0.333 |
| sol | isabelle | cycle | reparation_chain | 2 | 0.0 |
| sol | isabelle | cycle | undercutter | 2 | 0.417 |
| sol | isabelle | dsp | closure | 2 | 0.0 |
| sol | isabelle | dsp | conditional | 2 | 0.0 |
| sol | isabelle | dsp | ctd | 2 | 0.417 |
| sol | isabelle | dsp | epistemic_threshold | 2 | 0.0 |
| sol | isabelle | dsp | exception_distant | 2 | 0.0 |
| sol | isabelle | dsp | exception_local | 2 | 0.0 |
| sol | isabelle | dsp | graded | 2 | 0.0 |
| sol | isabelle | dsp | lex_specialis | 2 | 0.0 |
| sol | isabelle | dsp | maintenance | 2 | 0.0 |
| sol | isabelle | dsp | plain | 2 | 0.0 |
| sol | isabelle | dsp | priority_explicit | 2 | 0.25 |
| sol | isabelle | dsp | priority_implicit | 2 | 0.0 |
| sol | isabelle | dsp | reparation_chain | 2 | 0.0 |
| sol | isabelle | dsp | undercutter | 2 | 0.0 |
| sol | isabelle | hyprej | closure | 2 | 0.0 |
| sol | isabelle | hyprej | conditional | 2 | 0.0 |
| sol | isabelle | hyprej | ctd | 2 | 0.333 |
| sol | isabelle | hyprej | epistemic_threshold | 2 | 0.25 |
| sol | isabelle | hyprej | exception_distant | 2 | 0.0 |
| sol | isabelle | hyprej | exception_local | 2 | 0.25 |
| sol | isabelle | hyprej | graded | 2 | 0.75 |
| sol | isabelle | hyprej | lex_specialis | 2 | 0.083 |
| sol | isabelle | hyprej | maintenance | 2 | 0.25 |
| sol | isabelle | hyprej | plain | 2 | 0.0 |
| sol | isabelle | hyprej | priority_explicit | 2 | 0.833 |
| sol | isabelle | hyprej | priority_implicit | 2 | 0.583 |
| sol | isabelle | hyprej | reparation_chain | 2 | 0.333 |
| sol | isabelle | hyprej | undercutter | 2 | 0.417 |
| sol | isabelle | refine | closure | 2 | 0.0 |
| sol | isabelle | refine | conditional | 2 | 0.083 |
| sol | isabelle | refine | ctd | 2 | 0.0 |
| sol | isabelle | refine | epistemic_threshold | 2 | 0.0 |
| sol | isabelle | refine | exception_distant | 2 | 0.0 |
| sol | isabelle | refine | exception_local | 2 | 0.25 |
| sol | isabelle | refine | graded | 2 | 0.75 |
| sol | isabelle | refine | lex_specialis | 2 | 0.0 |
| sol | isabelle | refine | maintenance | 2 | 0.25 |
| sol | isabelle | refine | plain | 2 | 0.0 |
| sol | isabelle | refine | priority_explicit | 2 | 0.833 |
| sol | isabelle | refine | priority_implicit | 2 | 0.333 |
| sol | isabelle | refine | reparation_chain | 2 | 0.333 |
| sol | isabelle | refine | undercutter | 2 | 0.417 |
| sol | isabelle | sc | closure | 2 | 0.0 |
| sol | isabelle | sc | conditional | 2 | 0.0 |
| sol | isabelle | sc | ctd | 2 | 0.333 |
| sol | isabelle | sc | epistemic_threshold | 2 | 0.0 |
| sol | isabelle | sc | exception_distant | 2 | 0.0 |
| sol | isabelle | sc | exception_local | 2 | 0.417 |
| sol | isabelle | sc | graded | 2 | 0.75 |
| sol | isabelle | sc | lex_specialis | 2 | 0.0 |
| sol | isabelle | sc | maintenance | 2 | 0.083 |
| sol | isabelle | sc | plain | 2 | 0.0 |
| sol | isabelle | sc | priority_explicit | 2 | 0.417 |
| sol | isabelle | sc | priority_implicit | 2 | 0.333 |
| sol | isabelle | sc | reparation_chain | 2 | 0.167 |
| sol | isabelle | sc | undercutter | 2 | 0.417 |
| sol | isabelle | zero_shot | closure | 2 | 0.0 |
| sol | isabelle | zero_shot | conditional | 2 | 0.0 |
| sol | isabelle | zero_shot | ctd | 2 | 0.0 |
| sol | isabelle | zero_shot | epistemic_threshold | 2 | 0.0 |
| sol | isabelle | zero_shot | exception_distant | 2 | 0.0 |
| sol | isabelle | zero_shot | exception_local | 2 | 0.25 |
| sol | isabelle | zero_shot | graded | 2 | 0.333 |
| sol | isabelle | zero_shot | lex_specialis | 2 | 0.0 |
| sol | isabelle | zero_shot | maintenance | 2 | 0.25 |
| sol | isabelle | zero_shot | plain | 2 | 0.0 |
| sol | isabelle | zero_shot | priority_explicit | 2 | 0.833 |
| sol | isabelle | zero_shot | priority_implicit | 2 | 0.333 |
| sol | isabelle | zero_shot | reparation_chain | 2 | 0.333 |
| sol | isabelle | zero_shot | undercutter | 2 | 0.25 |
| sol | lean | bok | closure | 2 | 0.167 |
| sol | lean | bok | conditional | 2 | 0.083 |
| sol | lean | bok | ctd | 2 | 0.417 |
| sol | lean | bok | epistemic_threshold | 2 | 0.75 |
| sol | lean | bok | exception_distant | 2 | 0.0 |
| sol | lean | bok | exception_local | 2 | 0.0 |
| sol | lean | bok | graded | 2 | 0.583 |
| sol | lean | bok | lex_specialis | 2 | 0.167 |
| sol | lean | bok | maintenance | 2 | 0.333 |
| sol | lean | bok | plain | 2 | 0.0 |
| sol | lean | bok | priority_explicit | 2 | 0.833 |
| sol | lean | bok | priority_implicit | 2 | 0.333 |
| sol | lean | bok | reparation_chain | 2 | 0.0 |
| sol | lean | bok | undercutter | 2 | 0.25 |
| sol | lean | cycle | closure | 2 | 0.167 |
| sol | lean | cycle | conditional | 2 | 0.083 |
| sol | lean | cycle | ctd | 2 | 0.417 |
| sol | lean | cycle | epistemic_threshold | 2 | 0.333 |
| sol | lean | cycle | exception_distant | 2 | 0.0 |
| sol | lean | cycle | exception_local | 2 | 0.0 |
| sol | lean | cycle | graded | 2 | 0.667 |
| sol | lean | cycle | lex_specialis | 2 | 0.167 |
| sol | lean | cycle | maintenance | 2 | 0.333 |
| sol | lean | cycle | plain | 2 | 0.0 |
| sol | lean | cycle | priority_explicit | 2 | 0.5 |
| sol | lean | cycle | priority_implicit | 2 | 0.417 |
| sol | lean | cycle | reparation_chain | 2 | 0.0 |
| sol | lean | cycle | undercutter | 2 | 0.25 |
| sol | lean | dsp | closure | 2 | 0.333 |
| sol | lean | dsp | conditional | 2 | 0.0 |
| sol | lean | dsp | ctd | 2 | 0.833 |
| sol | lean | dsp | epistemic_threshold | 2 | 0.417 |
| sol | lean | dsp | exception_distant | 2 | 0.167 |
| sol | lean | dsp | exception_local | 2 | 0.333 |
| sol | lean | dsp | graded | 2 | 0.333 |
| sol | lean | dsp | lex_specialis | 2 | 0.417 |
| sol | lean | dsp | maintenance | 2 | 0.167 |
| sol | lean | dsp | plain | 2 | 0.0 |
| sol | lean | dsp | priority_explicit | 2 | 0.417 |
| sol | lean | dsp | priority_implicit | 2 | 0.5 |
| sol | lean | dsp | reparation_chain | 2 | 0.0 |
| sol | lean | dsp | undercutter | 2 | 0.25 |
| sol | lean | hyprej | closure | 2 | 0.667 |
| sol | lean | hyprej | conditional | 2 | 0.083 |
| sol | lean | hyprej | ctd | 2 | 0.417 |
| sol | lean | hyprej | epistemic_threshold | 2 | 0.75 |
| sol | lean | hyprej | exception_distant | 2 | 0.167 |
| sol | lean | hyprej | exception_local | 2 | 0.0 |
| sol | lean | hyprej | graded | 2 | 0.583 |
| sol | lean | hyprej | lex_specialis | 2 | 0.167 |
| sol | lean | hyprej | maintenance | 2 | 0.333 |
| sol | lean | hyprej | plain | 2 | 0.0 |
| sol | lean | hyprej | priority_explicit | 2 | 0.833 |
| sol | lean | hyprej | priority_implicit | 2 | 0.667 |
| sol | lean | hyprej | reparation_chain | 2 | 0.5 |
| sol | lean | hyprej | undercutter | 2 | 0.583 |
| sol | lean | refine | closure | 2 | 0.167 |
| sol | lean | refine | conditional | 2 | 0.083 |
| sol | lean | refine | ctd | 2 | 0.417 |
| sol | lean | refine | epistemic_threshold | 2 | 0.75 |
| sol | lean | refine | exception_distant | 2 | 0.0 |
| sol | lean | refine | exception_local | 2 | 0.0 |
| sol | lean | refine | graded | 2 | 0.583 |
| sol | lean | refine | lex_specialis | 2 | 0.167 |
| sol | lean | refine | maintenance | 2 | 0.333 |
| sol | lean | refine | plain | 2 | 0.0 |
| sol | lean | refine | priority_explicit | 2 | 0.833 |
| sol | lean | refine | priority_implicit | 2 | 0.333 |
| sol | lean | refine | reparation_chain | 2 | 0.0 |
| sol | lean | refine | undercutter | 2 | 0.25 |
| sol | lean | sc | closure | 2 | 0.167 |
| sol | lean | sc | conditional | 2 | 0.083 |
| sol | lean | sc | ctd | 2 | 0.417 |
| sol | lean | sc | epistemic_threshold | 2 | 0.333 |
| sol | lean | sc | exception_distant | 2 | 0.0 |
| sol | lean | sc | exception_local | 2 | 0.0 |
| sol | lean | sc | graded | 2 | 0.667 |
| sol | lean | sc | lex_specialis | 2 | 0.167 |
| sol | lean | sc | maintenance | 2 | 0.333 |
| sol | lean | sc | plain | 2 | 0.0 |
| sol | lean | sc | priority_explicit | 2 | 0.75 |
| sol | lean | sc | priority_implicit | 2 | 0.75 |
| sol | lean | sc | reparation_chain | 2 | 0.0 |
| sol | lean | sc | undercutter | 2 | 0.25 |
| sol | lean | zero_shot | closure | 2 | 0.167 |
| sol | lean | zero_shot | conditional | 2 | 0.083 |
| sol | lean | zero_shot | ctd | 2 | 0.417 |
| sol | lean | zero_shot | epistemic_threshold | 2 | 0.75 |
| sol | lean | zero_shot | exception_distant | 2 | 0.0 |
| sol | lean | zero_shot | exception_local | 2 | 0.0 |
| sol | lean | zero_shot | graded | 2 | 0.583 |
| sol | lean | zero_shot | lex_specialis | 2 | 0.167 |
| sol | lean | zero_shot | maintenance | 2 | 0.333 |
| sol | lean | zero_shot | plain | 2 | 0.0 |
| sol | lean | zero_shot | priority_explicit | 2 | 0.833 |
| sol | lean | zero_shot | priority_implicit | 2 | 0.333 |
| sol | lean | zero_shot | reparation_chain | 2 | 0.0 |
| sol | lean | zero_shot | undercutter | 2 | 0.25 |
