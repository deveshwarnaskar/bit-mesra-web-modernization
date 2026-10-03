import { LinearGradient } from "expo-linear-gradient";
import { StyleSheet, View } from "react-native";
type ArtVariant = "home" | "academics" | "events" | "research";
const PALETTES: Record<ArtVariant, readonly [string,string,string,string]> = {
 home: ["rgba(255,112,95,0.34)","rgba(128,104,240,0.54)","rgba(255,196,85,0.54)","#271C60"],
 academics: ["rgba(255,196,85,0.40)","rgba(128,104,240,0.54)","rgba(189,245,107,0.45)","#32246B"],
 events: ["rgba(255,112,95,0.60)","rgba(255,138,169,0.42)","rgba(255,196,85,0.50)","#51245C"],
 research: ["rgba(189,245,107,0.32)","rgba(69,153,244,0.48)","rgba(128,104,240,0.48)","#172E63"],
};
export function ArtBackdrop({ variant }: { variant: ArtVariant }) {
 const c=PALETTES[variant];
 return <View pointerEvents="none" style={StyleSheet.absoluteFill}>
  <LinearGradient colors={["rgba(23,19,56,0.08)",c[1],c[3]]} locations={[0,0.62,1]} style={StyleSheet.absoluteFill}/>
  <View style={[styles.sun,{backgroundColor:c[2]}]}/>
  <View style={[styles.sunRing,{borderColor:c[2]}]}/>
  <View style={[styles.disc,{backgroundColor:c[0]}]}/>
  <View style={[styles.ribbon,{backgroundColor:c[0]}]}/>
  <View style={styles.track}/>
  <View style={styles.trackSmall}/>
 </View>;
}
const styles=StyleSheet.create({
 sun:{position:"absolute",width:190,height:190,right:-70,top:80,borderRadius:100},
 sunRing:{position:"absolute",width:258,height:258,right:-104,top:46,borderRadius:130,borderWidth:2,opacity:0.8},
 disc:{position:"absolute",width:240,height:240,left:-142,bottom:38,borderRadius:120},
 ribbon:{position:"absolute",width:350,height:62,right:-145,top:345,opacity:0.7,transform:[{rotate:"-27deg"}]},
 track:{position:"absolute",width:250,height:250,right:-92,top:76,borderWidth:1,borderColor:"rgba(255,248,243,0.48)",borderRadius:38,transform:[{rotate:"22deg"}]},
 trackSmall:{position:"absolute",width:130,height:130,left:-74,bottom:90,borderWidth:2,borderColor:"rgba(189,245,107,0.58)",borderRadius:65},
});
