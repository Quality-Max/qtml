/**
 * Prism.js language definition for QTML (Quality Testing Meta Language)
 * https://github.com/Quality-Max/qtml
 *
 * Covers QTML/1.0 spec: contracts, intents, personas, fixtures,
 * constraints, variations, healing, triggers, discover, and AXP messages.
 */
Prism.languages.qtml = {
    'comment': [
        { pattern: /\/\*[\s\S]*?\*\//, greedy: true },
        { pattern: /#.*/, greedy: true }
    ],
    'version': {
        pattern: /\bQTML(?:-AXP)?\/[\d.]+\b/,
        alias: 'important'
    },
    'annotation': {
        pattern: /@[a-zA-Z_][\w.]*\([^)]*\)/,
        greedy: true,
        inside: {
            'annotation-tag': { pattern: /@[a-zA-Z_][\w.]*/, alias: 'builtin' },
            'string': { pattern: /"[^"]*"/, greedy: true },
            'number': /\b\d+(?:\.\d+)?\b/,
            'punctuation': /[(),]/
        }
    },
    'string': {
        pattern: /"[^"]*"/,
        greedy: true,
        inside: {
            'interpolation': {
                pattern: /\{[a-zA-Z_]\w*\}/,
                alias: 'variable'
            }
        }
    },
    'operator': [
        {
            pattern: /\b(?:AND|OR|NOT|THEN|WITHIN|ON|CONTAINS|MATCHES|EXISTS)\b/,
            alias: 'keyword'
        },
        {
            pattern: /->|==|!=|<=|>=|<|>/
        }
    ],
    'mandatory': {
        pattern: /^(\s*)!/m,
        lookbehind: false,
        alias: 'important'
    },
    'control-keyword': {
        pattern: /\b(?:contract|discover|import|as)\b/,
        alias: 'keyword'
    },
    'block-keyword': {
        pattern: /\b(?:context|persona|fixture|intent|triggers|trigger_context|security|attributes|patterns|healing|network|codegen|agents|state|constraints|variations|risk_overrides|evidence)\b/,
        alias: 'keyword'
    },
    'gherkin-keyword': {
        pattern: /\b(?:given|when|then|describe|requires|type|independent|format|source|data|analyze|depth|output)\b(?=\s*:)/,
        alias: 'tag'
    },
    'intent-type': {
        pattern: /\b(?:e2e|api|unit|functional|performance|security|accessibility|visual)\b/,
        alias: 'class-name'
    },
    'enum-value': {
        pattern: /\b(?:oauth2|basic|api-key|email_password|sso|none|low|medium|high|critical|staging|production|local|preview|semantic_retry|locator_repair|ai_suggestion|visual_match|full|shallow|json|csv|camelCase|snake_case|auto|expect|assert|should|wcag-aa|wcag-aaa|log|notify|update_contract|fail|skip|playwright|cypress|selenium)\b/,
        alias: 'constant'
    },
    'domain-prefix': {
        pattern: /\b(?:web|api|auth|perf|a11y|sec|visual|mobile|data|persona|cart|order|email|console|inventory|validation|error|message|button|fixture)\./,
        alias: 'namespace'
    },
    'builtin-function': {
        pattern: /\b(?:env|secret|device|targeted|escalate|on_deploy|on_pr|on_schedule|on_codegen|on_request|on_change)\s*(?=\()/,
        alias: 'function'
    },
    'boolean': {
        pattern: /\b(?:true|false)\b/,
        alias: 'boolean'
    },
    'duration': {
        pattern: /\b\d+(?:\.\d+)?(?:ms|s|m|h)\b/,
        alias: 'number'
    },
    'number': /\b\d+(?:\.\d+)?%?\b/,
    'punctuation': /[{}[\](),:]/
};
