import { readCommitment } from "./vara-rpc.mjs";
const input = JSON.parse(process.argv[2] ?? "{}");
console.log("BLACKBOX_ANCHOR=" + JSON.stringify(await readCommitment(input, process.argv[3])));
