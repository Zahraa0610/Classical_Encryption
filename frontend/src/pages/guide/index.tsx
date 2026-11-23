import { Link } from "react-router-dom";
import type { PageEntry } from "../../core/types";

function Guide() {
  return <article className="guide">
    <div className="eyebrow">USER GUIDE</div>
    <h1>How to use CipherLab</h1>
    <p className="muted">New to CipherLab? Start with the cipher workbench, learn how the letters change, then put your skills into practice. You can return to this guide from the sidebar at any time.</p>
    <nav className="guide-contents" aria-label="Manual sections">
      <a href="#quick-start">Quick start</a><a href="#find-your-way">Find your way</a><a href="#keys">Cipher keys</a><a href="#training">Training</a><a href="#progress">Progress</a><a href="#help">Help</a>
    </nav>
    <section className="card guide-start" id="quick-start">
      <div className="eyebrow">YOUR FIRST FIVE MINUTES</div><h2>Send your first secret message</h2>
      <ol className="guide-steps">
        <li><strong>Open the Caesar workbench.</strong> Choose Caesar from the sidebar or its card in the cipher library on <Link to="/">Overview</Link>.</li>
        <li><strong>Set Shift to 3.</strong> The key tells the decoder how to change the letters.</li>
        <li><strong>Enter HELLO.</strong> Select the <b>Encrypt</b> operation and type it into <b>Original message</b>, then select <b>Encrypt message</b>.</li>
        <li><strong>Look for KHOOR.</strong> Your encrypted message appears in the output panel, <b>Encrypted result</b>. Below it, use <b>Previous</b> and <b>Next</b> to explore the transformation steps.</li>
        <li><strong>Decrypt the result.</strong> Select <b>Decrypt this result</b>. This fills the input and switches the operation to Decrypt. Keep Shift at 3, then select <b>Decrypt message</b>. The result should be HELLO again.</li>
      </ol>
      <p className="guide-tip">Prefer a ready-made message? Select <b>Try a sample</b>, then <b>Encrypt message</b>. Use <b>Copy result</b> to copy the output.</p>
      <Link className="button primary" to="/cipher/caesar">Open the Caesar workbench</Link>
    </section>
    <section id="find-your-way"><h2>Find your way around</h2><div className="guide-grid">
      <div className="card"><h3>Overview</h3><p>Browse or search the cipher library, see saved results, and choose a learning activity. Click the CipherLab logo to return here.</p><Link to="/">Open overview</Link></div>
      <div className="card"><h3>Cipher workbenches</h3><p>A safe place to experiment. Set a key, enter a message, and encrypt or decrypt it. Follow the steps to understand the result. Workbench experiments do not save training results.</p><Link to="/cipher/caesar">Open a workbench</Link></div>
      <div className="card"><h3>Practice</h3><p>Guided training where you predict the output of individual steps. Hints and explanations help you learn at your own pace.</p><Link to="/practice">Open practice</Link></div>
      <div className="card"><h3>Speed Test &amp; Dashboard</h3><p>Test your speed and accuracy, then review saved results and recommendations on the Dashboard. Light and dark display options are at the bottom of the sidebar.</p><Link to="/dashboard">Open dashboard</Link></div>
    </div></section>
    <section className="card" id="keys"><h2>Choose the right key</h2><p className="muted">Plaintext is your original message. Ciphertext is its encrypted form. The key controls the transformation. To decrypt, select the same cipher and key used to encrypt.</p>
      <div className="guide-table"><table><caption>Keys for the cipher systems</caption><thead><tr><th scope="col">Cipher</th><th scope="col">What to enter</th><th scope="col">Try this</th></tr></thead><tbody>
        <tr><th scope="row">Caesar</th><td>A shift from 0 to 25.</td><td>Shift: <code>3</code></td></tr>
        <tr><th scope="row">Mono-alphabetic</th><td>A scrambled alphabet containing all 26 letters, each exactly once. Random key can generate one.</td><td><code>QWERTYUIOPASDFGHJKLZXCVBNM</code></td></tr>
        <tr><th scope="row">Affine</th><td>Choose a valid multiplier using the buttons below the key fields, and a shift from 0 to 25.</td><td>a: <code>5</code>, b: <code>8</code></td></tr>
        <tr><th scope="row">Hill</th><td>Select a 2-by-2 or 3-by-3 matrix. Its determinant must be coprime with 26. Output details show the matrix and its inverse.</td><td>2-by-2 rows: <code>3, 3</code> and <code>2, 5</code></td></tr>
        <tr><th scope="row">Vigenere</th><td>A keyword or phrase containing letters.</td><td><code>LEMON</code></td></tr>
        <tr><th scope="row">Playfair</th><td>A keyword or phrase used to build a letter grid.</td><td><code>PLAYFAIR EXAMPLE</code></td></tr>
      </tbody></table></div><p className="guide-tip">Playfair works in letter pairs. It merges I/J and may add filler letters, so decrypted text can differ from the exact original. Hill also pads incomplete letter blocks with X and keeps these letters during decryption. Read the transformation steps to see how your message was prepared.</p>
    </section>
    <section id="training"><h2>Train, then challenge yourself</h2><div className="guide-grid">
      <div className="card"><h3>Practice: learn the method</h3><ol><li>Choose a cipher and key. Use <b>Random key</b> if you want one generated.</li><li>Enter a short message, or leave it blank for a random one. Select <b>Start practice</b>.</li><li>Read each step. When asked, type your predicted output and select <b>Check answer</b>.</li><li>Use <b>Hint</b> for help or <b>Show me</b> to reveal the answer. Revealing an answer counts as a missed question.</li><li>Select <b>Next step</b>, then <b>Finish practice</b> at the end. Review missed steps on the results screen.</li></ol><p className="guide-tip">Finish the run to save your result. Exit practice returns to setup without saving the unfinished run.</p><Link className="button" to="/practice">Start practice</Link></div>
      <div className="card"><h3>Speed Test: measure your skills</h3><ol><li>Select at least one cipher. For your first test, try Caesar on its own.</li><li>Choose 5, 10, or 20 questions, then select <b>Start test</b>.</li><li>Read the supplied key and question carefully: you may need one step's output or the whole ciphertext.</li><li>Type your answer and select <b>Check</b>. Review the feedback, then select <b>Next question</b>.</li><li>After the final answer, select <b>See results</b> to finish and save. Review your score, timing, and answers.</li></ol><p className="guide-tip">The timer measures how long you take to answer; it does not impose a countdown deadline. Feedback review time is excluded.</p><Link className="button" to="/speedtest">Try a speed test</Link></div>
    </div></section>
    <section className="card" id="progress"><h2>Understand your progress</h2><p>Finished practice and speed-test results feed your Dashboard and Overview progress panel. Check the save confirmation on the results screen. This version uses a shared guest session: results belong to the running server and reset when it restarts.</p><ul><li><b>Questions answered:</b> the total number of questions in saved training results.</li><li><b>Correct answers:</b> the number you answered correctly.</li><li><b>Level and XP:</b> each saved correct answer adds 10 XP. Every 100 XP adds a level, starting at Level 1. These are calculated from the shared guest results.</li><li><b>Accuracy:</b> the percentage of saved questions you answered correctly.</li><li><b>Training runs:</b> counts saved attempt records. A speed test with multiple ciphers saves a record for each cipher used.</li><li><b>Dashboard:</b> compare results by cipher, check average time per speed-test question, and find your next recommended cipher after answering at least three questions on it.</li></ul><Link to="/dashboard">Review your progress</Link></section>
    <section className="card"><h2>Explore the extra tools</h2><h3>Birthday attack lab</h3><p>Open <Link to="/birthday">Birthday attack</Link>, choose a fingerprint size and attempt limit, and select <b>Hunt for a collision</b>. Compare the two different messages with matching truncated hash bits. If no collision appears, retry or use fewer bits. This extra hash lab is separate from classical ciphers and does not save training results.</p><h3>Extended Euclid</h3><p>Open <Link to="/euclid">Extended Euclid</Link>, enter an integer and modulus, then select <b>Find inverse</b>. Try 15 modulo 26 to get 7. Read the table and verification equation; if the gcd is not 1, no inverse exists. Calculator use does not save training results.</p></section>
    <section id="help"><h2>Need a hand?</h2>
      <details className="guide-faq"><summary>Where should I begin?</summary><p>Follow the Caesar quick start above. Once you understand the shift, try a Caesar practice run before adding other ciphers.</p></details>
      <details className="guide-faq"><summary>The workbench will not run, or the cipher library is empty.</summary><p>Enter a message first; encryption and decryption buttons stay disabled when the input is blank. If you see a connection error or no ciphers, the site's Flask backend needs to be running. Ask the person hosting CipherLab to check it, then retry or refresh.</p></details>
      <details className="guide-faq"><summary>My key is rejected or my decrypted message looks wrong.</summary><p>Read the key error, check the key rules above, and confirm that you selected the original cipher and key. Use a short English-letter message to begin. Playfair may include filler letters and combine I/J; the steps explain its preparation.</p></details>
      <details className="guide-faq"><summary>Why is my progress missing?</summary><p>Decoder experiments do not save training results. Finish Practice or select See results after a Speed Test, and check the save message. If saving failed, check the server connection. Return to Overview or the Dashboard after a saved run to load the updated totals.</p></details>
      <details className="guide-faq"><summary>Copy result did not copy anything.</summary><p>If your browser blocks clipboard access, select the output text and copy it using your keyboard or your device's copy menu.</p></details>
    </section>
  </article>;
}
const page: PageEntry = { path: "/guide", label: "User guide", Component: Guide, order: 0 };
export default page;
