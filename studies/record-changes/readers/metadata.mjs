// The signed study and the local trials have different observations and files.
const site='https://openenv.workgrade.org/';
const org={
  '@type':'Organization','@id':'https://workgrade.org/#organization',name:'Workgrade',
  url:'https://workgrade.org/',parentOrganization:{'@type':'Organization',name:'Utlyze',url:'https://www.utlyze.com/'},
  sameAs:['https://github.com/WorkgradeAI','https://x.com/WorkgradeAI',
    'https://www.linkedin.com/showcase/workgradeai/','https://workgradeai.substack.com/',
    'https://www.youtube.com/@WorkgradeBenchmarks']
};
const repo='https://github.com/WorkgradeAI/';
const sources=repo+'workgrade-benchmarks/tree/51b91474479305f1e151ea9d04a87cd0b2bf32a8/';
const info={
  runs:{
    name:'Workgrade changing instructions, 900 decisions across 12 local Qwen trials',
    description:'Four model and software setups each attempted 15 simulated jobs under five record conditions three times. Each row compares the record code, amount and action in a final reply with the answer key. The table gives all 900 job grades, including missing answers, and links to the source replies. These practice trials are separate from the signed study.',
    measurementTechnique:'Exact match of record, amount and action for each job in a single text reply or the final file.',
    variableMeasured:['Record code','Amount in the requested unit','Next action','Pass or miss'],
    isBasedOn:[repo+'workgrade-inspect/tree/v1.0.0/examples',sources+'integrations/exgentic',sources+'integrations/nemo-gym'],
    files:[['decisions.csv','All 900 practice decisions']]
  },
  changes:{
    name:'Workgrade changing instructions, 435 matched decisions before and after reversing records',
    description:'This comparison matches 29 model setups on 15 simulated jobs. For each decision it includes three replies to the original prompt and one reply with the records reversed. The answer key stays fixed. The full file contains 435 pairs. The 23-row subset shows every grade change between original A and the reversed list.',
    measurementTechnique:'Within each setup and job, compare the pass or fail grade across three original lists and one reversed list.',
    variableMeasured:['Original and reversed grades','Change in grade','Change in action','Repeat consistency'],
    isBasedOn:[sources+'studies/record-changes','https://huggingface.co/datasets/Cryptojim/workgrade-record-changes'],
    citation:'https://doi.org/10.5281/zenodo.25171141',
    files:[['all-pairs.csv','All 435 matched pairs'],['changed-decisions.csv','Subset of 23 changed decisions']]
  }
};
export function metadata(key){
  const {files,...details}=info[key];
  const url=site+key+'/';
  const graph=[org,{'@type':'WebPage','@id':url+'#page',url,name:details.name,inLanguage:'en',
    mainEntity:{'@id':url+'#dataset'},publisher:{'@id':org['@id']}},
    {'@type':'Dataset','@id':url+'#dataset',url,...details,
      creator:{'@id':org['@id']},isAccessibleForFree:true,inLanguage:'en',datePublished:'2026-12-13',
      keywords:['AI evaluation','instruction following','model reliability','simulated work orders'],
      distribution:files.map(([file,name])=>({'@type':'DataDownload',name,contentUrl:url+file,encodingFormat:'text/csv'}))}
  ];
  const value=JSON.stringify({'@context':'https://schema.org','@graph':graph}).replaceAll('<','\\u003c');
  return '<script type="application/ld+json">'+value+'</script>';
}
