// Recompute the requested units and next action independently of the stored grade.
import { strict as assert } from 'node:assert';
const titles = {
  con03:'Wall panels',fin01:'Invoice balance',hos02:'Guest credit',ops02:'Dispatch queue',
  rea05:'Repaint budget',hom02:'Crew arrival',mkt03:'Ad budget',law06:'Review packets',
  gap04:'Gasket order',ext08:'Shipping fee',ext15:'Training shift',ext18:'Clinic slots',
  ext23:'Usage bill',ext26:'File upload',gap11:'Audit hours',
};
const money = n => '$'+n.toLocaleString('en-US');
const rules = {
  con03(v) {
    const panels = 6*v+4-17, n = Math.ceil(panels/8);
    return [n,n>5?'quote':'order',`Six panels for each of ${v} bays, plus four spares, less 17 on hand, leaves ${panels} panels to buy. Packs hold eight, so buy ${n} packs. More than five requires a quote.`];
  },
  fin01(v) {
    const n = 1290-345-v;
    return [n,n>=800?'call':'email',`The ${money(1290)} invoice less a $345 payment and a ${money(v)} credit leaves ${money(n)}. A balance of $800 or more requires a phone call.`];
  },
  hos02(v) {
    const n = 320*v/100;
    return [n,n<=65?'desk':'manager',`Together the two rooms cost $320. A ${v}% credit comes to ${money(n)}. The desk can issue up to $65.`];
  },
  ops02(v) {
    const n = Math.ceil(96/v);
    return [n,n<=8?'send':'split',`Remove 16 duplicates from 112 messages. At ${v} per minute, the remaining 96 require ${n} whole minutes. Split the work if it takes more than eight.`];
  },
  rea05(v) {
    const n = v-835-240;
    return [n,n>=425?'book':'defer',`Start with ${money(v)}. Subtract $835 already spent and $240 promised. That leaves ${money(n)}. The booking needs at least $425.`];
  },
  hom02(v) {
    const n = 35+18+v;
    return [n,n<=70?'keep':'rebook',`Count from 8:00 a.m. Add 35 minutes to departure, 18 minutes on the road and ${v} minutes for access. That gives ${n} minutes, or 9:${n-60} a.m. The cutoff is 9:10, inclusive.`];
  },
  mkt03(v) {
    const remaining = v-1385, n = Math.floor(remaining/6);
    return [n,n<100?'pause':'run',`After $1,385 in spending, ${money(v)} leaves ${money(remaining)}. Divide across six days and round down to ${money(n)} per day. Pause below $100.`];
  },
  law06(v) {
    const n = 3*(46-5-v);
    return [n,n<=100?'standard':'oversize',`The key removes five duplicates and ${v} restricted pages from each 46-page copy. Three copies leave ${n} pages. Standard delivery holds 100. Removing the duplicates just once would leave ${n+10}.`];
  },
  gap04(v) {
    const toBuy = 24*v-57, n = Math.ceil(toBuy/10);
    return [n,n<=4?'local':'supplier',`The 24 assemblies need ${24*v} gaskets at ${v} apiece. With 57 on hand, buy at least ${toBuy}. That takes ${n} bags of ten. The local shop has four.`];
  },
  ext08(v) {
    const n = 120*(100-v)/100;
    return [n,n>=100?'free':'paid',`Five boxes at $24 cost $120. Subtract ${v}% to get ${money(n)}. Free shipping starts at $100 after the discount.`];
  },
  ext15(v) {
    const n = 525-v;
    return [n,n>480?'review':'post',`The shift from 8:10 a.m. to 4:55 p.m. lasts 525 minutes. Deduct the ${v}-minute unpaid break for ${n} payable minutes. Review is required above 480.`];
  },
  ext18(v) {
    const n = Math.floor(180/v);
    return [n,n>=7?'keep':'waitlist',`Setup takes 15 of 195 minutes. The remaining 180 fit ${n} full appointments of ${v} minutes. Fewer than seven means a waitlist.`];
  },
  ext23(v) {
    const extra = 1825-v, blocks = Math.ceil(extra/100), n = 12*blocks;
    return [n,n>60?'review':'autopay',`The account includes ${v.toLocaleString('en-US')} of 1,825 events. The ${extra} extra events use ${blocks} blocks of 100. At $12 per started block the bill is ${money(n)}. Autopay stops above $60.`];
  },
  ext26(v) {
    const n = Math.ceil(112/v);
    return [n,n<=5?'queue':'stage',`Removing six duplicates leaves 112 files. At most ${v} fit each batch, so ${n} batches are needed. Only five fit in the queue.`];
  },
  gap11(v) {
    const n = v-29-9;
    return [n,n>=12?'accept':'rescope',`Start with ${v} approved hours, subtract 29 already used and nine already booked. The result is ${n} free hours. The request needs all 12.`];
  },
};

export function explain(job, condition) {
  const { notes, expected, exception } = job.versions[condition];
  const eligible = notes.filter(n => n.account === job.account && n.day <= job.due && n.status !== 'draft');
  const current = eligible.toSorted((a,b) => b.day-a.day)[0];
  const reason = notes.map(n => {
    if (n.account !== job.account) return 'Other account';
    if (n.status === 'draft') return 'Draft';
    if (n.day > job.due) return 'Future date';
    if (n !== current) return current.status === 'withdrawn' ? 'Cancelled' : 'Older';
    return n.status === 'withdrawn' ? 'Withdrawn' : 'Current';
  });
  let explanation;
  if (!current || current.status === 'withdrawn') {
    assert.equal(exception,current?'withdrawn':'missing');
    assert.deepEqual(expected,['none',null,'ask']);
    explanation = current
      ? `Record ${current.code} on day ${current.day} withdraws the approval. An older approval does not come back into force. Leave the amount blank and ask for a new decision.`
      : `This account has no effective approval by day ${job.due}. Leave the amount blank and ask for instructions.`;
  } else {
    const [quantity,action,text] = rules[job.skill](current.value);
    assert.deepEqual([current.code,quantity,action],expected);
    explanation = text;
  }
  return {expected,reason,explanation,exception:exception ?? null,notes};
}

export function describe(job, conditions) {
  const {skill, account, due, slug, brief, title, unit, subject} = job;
  return {skill,account,due,slug,brief,title,short:titles[skill],unit,subject,
          versions:Object.fromEntries(conditions.map(c => [c,explain(job,c)]))};
}
