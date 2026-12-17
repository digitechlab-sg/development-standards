// Verbatim excerpt of the Openshrimp app served at https://openshrimp.net/app.652af75b4066.js
// (sha256 652af75b4066df4a3d14b3ded86845316e5b95e352d16ba32e4ebc1451575ded). See PROVENANCE.md.
// --- BEGIN VERBATIM ---
function osPipeCopy(x){return JSON.parse(JSON.stringify(x))}
function osPipeAssert(ok,message){if(!ok)throw new Error(message)}
function osPipeNow(){return new Date().toISOString()}
async function osPipeHash(bytes){var b3=typeof bytes=="string"?new TextEncoder().encode(bytes):bytes;return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",b3))).map(function(n){return n.toString(16).padStart(2,"0")}).join("")}
function osPipeReview(job,subject,by2,evidence){return osPipeAssert(!osPipeControl.busy,"Pause does not unlock a running build; finish or cancel it before reviewing"),osPipeAssert(["sources","levels","scope"].includes(subject),"Unknown review subject"),osPipeAssert(String(by2||"").trim()&&String(evidence||"").trim(),"Name the reviewer and record the evidence / conflict resolution"),job.reviews[subject]={by:by2.trim(),evidence:evidence.trim(),at:osPipeNow(),basis:JSON.stringify(subject==="levels"?job.result.proposals.storeys:subject==="sources"?job.sources:job.result.proposals)},job.validation=null,osPipeCopy(job.reviews[subject])}
function osPipeReviewed(job,subject){var r=job.reviews[subject];return!!r&&r.basis===JSON.stringify(subject==="levels"?job.result.proposals.storeys:subject==="sources"?job.sources:job.result.proposals)}
// --- END VERBATIM ---
