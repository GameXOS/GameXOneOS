package tr.gamex.pilot;
final class Board {
    static String resolve(String m,String d,String soc){
        if ("SM-X110".equals(m)&&"gta9wifi".equals(d)&&"MT8781V/NA".equalsIgnoreCase(soc))return "Galaxy Tab A9 Wi-Fi";
        if ("SM-X610".equals(m)&&"gts9fepwifi".equals(d)&&"s5e8835".equalsIgnoreCase(soc))return "Galaxy Tab S9 FE+ Wi-Fi";
        return null;
    }
    static boolean canInstall(){return false;}
}
