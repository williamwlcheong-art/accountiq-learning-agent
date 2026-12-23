"use client";

import { useState } from "react";

const questions = [
  {
    question: "What does the sample equity range represent?",
    options: ["A guaranteed sale price", "An indicative value for shareholders after the stated adjustments", "The value of operating activities before debt and cash"],
    answer: 1,
    explanation: "Equity value follows the enterprise-to-equity bridge and the stated marketability adjustment. The range depends on assumptions and does not guarantee a sale price.",
    link: "#valuation-guide",
    linkLabel: "Review the valuation example",
  },
  {
    question: "What does the sample credit screening limit establish?",
    options: ["An approved loan amount", "Additional borrowing available today", "A gross screening ceiling before existing obligations and lender review"],
    answer: 2,
    explanation: "Existing debts, security and lender criteria still need review. The gross ceiling does not establish additional borrowing capacity or approval.",
    link: "#credit-guide",
    linkLabel: "Review the credit example",
  },
  {
    question: "How should you interpret the sample debt-service proxy?",
    options: ["It compares EBITDA with modelled proposed-facility payments", "It is a verified lender covenant calculation", "It includes all cash tax, investment and existing debt payments"],
    answer: 0,
    explanation: "The proxy uses EBITDA and proposed-facility interest and principal. Cash needs, existing debt and the lender’s own definitions require separate review.",
    link: "#credit-guide",
    linkLabel: "Review the cash-flow explanation",
  },
  {
    question: "What should you share in an initial pilot enquiry?",
    options: ["Your latest statements as email attachments", "General scope details only, while waiting for approved secure intake and terms", "Client account credentials so the operator can check access"],
    answer: 1,
    explanation: "The pilot cannot currently accept financial records. Keep statements, client information and credentials out of email enquiries.",
    link: "/pilot",
    linkLabel: "Review pilot availability",
  },
] as const;

export function ReportReadingCheck() {
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [checked, setChecked] = useState(false);
  const correct = questions.filter((question, index) => answers[index] === question.answer).length;

  return <section className="panel report-reading-check" aria-labelledby="reading-check-title">
    <h2 id="reading-check-title">Check your understanding</h2>
    <p>Try these optional questions about the fictional reports. Your answers stay on this page and are not sent or saved.</p>
    <form onSubmit={(event) => { event.preventDefault(); setChecked(true); }}>
      {questions.map((question, index) => <fieldset key={question.question}>
        <legend>{index + 1}. {question.question}</legend>
        {question.options.map((option, optionIndex) => <label key={option}>
          <input type="radio" name={`reading-check-${index}`} required checked={answers[index] === optionIndex}
            onChange={() => { setAnswers((current) => ({ ...current, [index]: optionIndex })); setChecked(false); }} />
          {option}
        </label>)}
        {checked && <div className="field-hint">
          <strong>{answers[index] === question.answer ? "Correct" : "Review this answer"}</strong>
          <p>{question.explanation}</p>
          <a href={question.link}>{question.linkLabel}</a>
        </div>}
      </fieldset>)}
      <div className="alert-actions">
        <button className="button button-primary" type="submit">Check answers</button>
        <button className="button button-secondary" type="button" onClick={() => { setAnswers({}); setChecked(false); }}>Reset answers</button>
      </div>
      {checked && <p role="status">{correct} of {questions.length} correct. Review the explanations above.</p>}
    </form>
  </section>;
}
