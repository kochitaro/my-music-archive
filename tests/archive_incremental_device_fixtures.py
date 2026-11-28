"""Generate portable synthetic backups only; never opens or edits browser storage."""
import argparse,json
from pathlib import Path
from archive_incremental_support import dataset,image_bank,OUT

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--count',type=int);parser.add_argument('--photos',action='store_true');parser.add_argument('--output',type=Path);args=parser.parse_args()
 if args.count is not None:
  if args.count<0:raise ValueError('count must be nonnegative')
  target=args.output or OUT/'device'/f'synthetic-{args.count}.json';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(dataset(args.count,photos=args.photos,bank=image_bank()),ensure_ascii=False,indent=2));print(target);return
 for name,n,photos in [('empty-0',0,False),('boundary-50',50,False),('boundary-51',51,False),('remaining-95',95,False),('groups-151',151,False),('multi-251-photos',251,True)]:
  target=OUT/'device'/(name+'.json');target.write_text(json.dumps(dataset(n,photos=photos,bank=image_bank()),ensure_ascii=False,indent=2));print(name,target.stat().st_size,flush=True)
if __name__=='__main__':main()
