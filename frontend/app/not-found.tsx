import Link from "next/link";
import { Icon } from "./icons";

export default function NotFound() {
  return (
    <section className="card notice">
      <h1>Draft not found</h1>
      <p>Check the draft address or start a new draft.</p>
      <Link href="/" className="button"><Icon name="plus" size={18} />New draft</Link>
    </section>
  );
}
