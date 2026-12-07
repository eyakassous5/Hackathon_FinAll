import { useEffect, useState } from "react";
import { api } from "./api";

export default function useDatabaseMode() {
  const [databaseMode, setDatabaseMode] = useState(null);
  useEffect(() => {
    let active = true;
    const expected = import.meta.env.VITE_RIZ9I_DB_MODE;
    api.environment().then(({ database_mode: mode }) => {
      if (active) setDatabaseMode(
        (mode === "local_v2" || mode === "supabase_v1") && (!expected || expected === mode) ? mode : "error",
      );
    }).catch(() => { if (active) setDatabaseMode("error"); });
    return () => { active = false; };
  }, []);
  return databaseMode;
}
