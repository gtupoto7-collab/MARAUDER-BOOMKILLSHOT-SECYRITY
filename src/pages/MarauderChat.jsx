import { useState } from "react";

export default function MarauderChat() {

  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: "Добре дошъл в MARAUDER SUPER BRAIN."
    }
  ]);

  const sendMessage = () => {

    if (!message.trim()) return;

    setMessages(prev => [
      ...prev,
      {
        role: "user",
        content: message
      }
    ]);

    setMessage("");

  };

  return (
    <div className="h-screen bg-black text-white overflow-hidden">

      <div className="absolute inset-0 bg-gradient-to-br from-black via-purple-950 to-black" />

      <div className="absolute inset-0 opacity-20">
        <div className="w-full h-full bg-[linear-gradient(rgba(128,0,255,.1)_1px,transparent_1px),linear-gradient(90deg,rgba(255,0,0,.1)_1px,transparent_1px)] bg-[size:40px_40px]" />
      </div>

      <div className="relative z-10 flex h-screen">

        <aside className="w-80 bg-black/60 border-r border-purple-800 backdrop-blur-xl">

          <div className="p-6 border-b border-purple-900">

            <h1 className="text-3xl font-black text-purple-400">
              MARAUDER
            </h1>

            <p className="text-zinc-400">
              SUPER BRAIN
            </p>

          </div>

          <div className="p-4 space-y-3">

            {[
              "MARAUDER CORE",
              "CYBER CORE",
              "RECON MASTER",
              "WEB WARDEN",
              "FORENSIC TRACE",
              "CODE FORGE",
              "MALWARE LAB",
              "KRAKEN X9"
            ].map((agent) => (

              <div
                key={agent}
                className="bg-black/40 border border-red-700 rounded-xl p-4"
              >
                <div className="font-bold text-red-400">
                  {agent}
                </div>

                <div className="text-xs text-green-400">
                  ONLINE
                </div>
              </div>

            ))}

          </div>

        </aside>

        <main className="flex-1 flex flex-col">

          <div className="h-16 border-b border-red-900 bg-black/50 backdrop-blur-xl flex items-center justify-between px-6">

            <div className="text-red-500 font-bold">
              MARAUDER COMMAND CENTER
            </div>

            <div className="flex gap-4">

              <div className="text-green-400">
                ● OLLAMA ONLINE
              </div>

              <div className="text-purple-400">
                ● 29 AGENTS
              </div>

            </div>

          </div>

          <div className="flex-1 overflow-y-auto p-8 space-y-4">

            {messages.map((msg, index) => (

              <div
                key={index}
                className={
                  msg.role === "user"
                    ? "max-w-3xl ml-auto"
                    : "max-w-3xl"
                }
              >

                <div
                  className={
                    msg.role === "user"
                      ? "bg-red-900/30 border border-red-600 rounded-3xl p-5"
                      : "bg-purple-900/30 border border-purple-600 rounded-3xl p-5"
                  }
                >
                  {msg.content}
                </div>

              </div>

            ))}

          </div>

          <div className="p-6 border-t border-red-900 bg-black/60 backdrop-blur-xl">

            <div className="flex gap-4">

              <button
                type="button"
                className="w-14 h-14 rounded-xl bg-purple-700"
              >
                📎
              </button>

              <button
                type="button"
                className="w-14 h-14 rounded-xl bg-red-700"
              >
                🎤
              </button>

              <input
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    sendMessage();
                  }
                }}
                placeholder="Ask MARAUDER SUPER BRAIN..."
                className="flex-1 h-14 bg-black/70 border border-purple-700 rounded-xl px-4 outline-none"
              />

              <button
                type="button"
                onClick={sendMessage}
                className="px-8 rounded-xl bg-gradient-to-r from-red-600 to-purple-600"
              >
                SEND
              </button>

            </div>

          </div>

        </main>

      </div>

    </div>
  );
}
