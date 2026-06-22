import { useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import { AuthScreen } from "./components/AuthScreen";
import { SiriInterface } from "./components/SiriInterface";

type Theme = "dark" | "light";

export default function App() {
  const [authed, setAuthed] = useState(false);
  const [theme, setTheme]   = useState<Theme>("dark");
  const [userId, setUserId] = useState<string>("");
  const [shortId, setShortId] = useState<string>("");
  const [seedPhrase, setSeedPhrase] = useState<string>("");

  const toggleTheme = () => setTheme(t => t === "dark" ? "light" : "dark");

  const handleAuth = (uid: string, sid: string, phrase: string) => {
    setUserId(uid);
    setShortId(sid);
    setSeedPhrase(phrase);
    setAuthed(true);
  };

  return (
    <div className="w-full h-screen overflow-hidden">
      <AnimatePresence mode="wait">
        {!authed ? (
          <motion.div key="auth" className="w-full h-full"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0, scale: 0.97 }}
            transition={{ duration: 0.4, ease: "easeInOut" }}>
            <AuthScreen onAuth={(uid, sid, phrase) => handleAuth(uid, sid, phrase)} theme={theme} onToggleTheme={toggleTheme} />
          </motion.div>
        ) : (
          <motion.div key="main" className="w-full h-full"
            initial={{ opacity: 0, scale: 1.02 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0 }}
            transition={{ duration: 0.5, ease: "easeOut" }}>
            <SiriInterface
              userId={userId}
              shortId={shortId}
              seedPhrase={seedPhrase}
              initialTheme={theme}
              onToggleTheme={toggleTheme}
            />
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
