"use client";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <html lang="en-AU">
      <body>
        <main>
          <h1>NSW Votes 2027</h1>
          <p>We could not load this page. Please try again shortly.</p>
          <button onClick={reset}>Try again</button>
        </main>
      </body>
    </html>
  );
}
