const { LanguageClient, TransportKind } = require("vscode-languageclient/node");
const vscode = require("vscode");

let client;

function activate(context) {
    const config = vscode.workspace.getConfiguration("qtml");

    if (config.get("lsp.enabled") === false) {
        return;
    }

    const command = config.get("lsp.path") || "qtml-lsp";

    const serverOptions = {
        command: command,
        transport: TransportKind.stdio,
    };

    const clientOptions = {
        documentSelector: [{ scheme: "file", language: "qtml" }],
    };

    client = new LanguageClient("qtml-lsp", "QTML Language Server", serverOptions, clientOptions);
    client.start();
}

function deactivate() {
    if (client) {
        return client.stop();
    }
}

module.exports = { activate, deactivate };
