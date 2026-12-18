package tr.gamex.pilot;
class BoardTest {
 public static void main(String[] args){
   int passed=0;
   for(String m:new String[]{"SM-X110","SM-X610","SM-X115","SM-X616B","SM-X510","SM-X110X",""})
    for(String d:new String[]{"gta9wifi","gts9fepwifi","gta9","gts9fe",""})
     for(String s:new String[]{"MT8781V/NA","s5e8835","MT8781V/CA","unknown",""}){
       boolean expected=(m+"/"+d+"/"+s).equals("SM-X110/gta9wifi/MT8781V/NA")||(m+"/"+d+"/"+s).equals("SM-X610/gts9fepwifi/s5e8835");
       if((Board.resolve(m,d,s)!=null)!=expected||Board.canInstall())throw new AssertionError();
       passed++;
     }
   System.out.println("PASS: "+passed+" board combinations, no install target");
 }
}
