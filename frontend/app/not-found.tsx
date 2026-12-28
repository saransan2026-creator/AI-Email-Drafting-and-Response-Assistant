import Link from "next/link";

export default function NotFound() {
  return (
    <section className="card notice">
      <h1>Draft not found</h1>
      <p>Check the draft address or start a new draft.</p>
      <Link href="/" className="button">New draft</Link>
    </section>
  );
}
