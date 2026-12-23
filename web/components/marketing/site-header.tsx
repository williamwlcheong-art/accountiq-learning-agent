"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import styles from "./marketing.module.css";

export function SiteHeader({ localUsabilitySandbox = false }: { localUsabilitySandbox?: boolean }) {
  const [open, setOpen] = useState(false);
  const toggle = useRef<HTMLButtonElement>(null);
  return <header className={styles.header}>
    <div className={styles.navInner}>
      <Link href="/" className={styles.brand} aria-label="AccountIQ home"><span className={styles.brandMark} aria-hidden="true">a<span>i</span></span>Account<span>IQ</span></Link>
      <button ref={toggle} className={styles.menuToggle} aria-expanded={open} aria-controls="site-navigation" onClick={() => setOpen(!open)}>{open ? "Close" : "Menu"}<span aria-hidden="true">{open ? "×" : "+"}</span></button>
      <nav id="site-navigation" aria-label="Main navigation" className={`${styles.navigation} ${open ? styles.navOpen : ""}`} onKeyDown={(event) => {
        if (event.key === "Escape") { setOpen(false); toggle.current?.focus(); }
      }}>
        {[["#reports", "Our reports"], ["#how-it-works", "How it works"], ["#sources", "The evidence"], ["#pricing", "Pricing"]].map(([href, label]) => <a key={href} href={href} onClick={() => setOpen(false)}>{label}</a>)}
        <Link className={styles.navSignIn} href="/login">{localUsabilitySandbox ? "Test account sign in" : "Operator sign in"} <span aria-hidden="true">↗</span></Link>
      </nav>
    </div>
  </header>;
}
