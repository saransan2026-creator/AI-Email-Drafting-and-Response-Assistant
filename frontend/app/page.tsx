import { DraftForm } from "./draft-form";

export default function Home() {
  return (
    <>
      <div className="page-heading">
        <h1>New draft</h1>
        <p>Paste the incoming email and tell us how you’d like to reply.</p>
      </div>
      <DraftForm />
    </>
  );
}
