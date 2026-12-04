package io.farmsteadfeast;
import java.util.function.BiPredicate;
/** Perfect assignment: every occupied FD input slot is used once. */
final class SlotMatcher {
    static boolean matches(int groups,int slots,BiPredicate<Integer,Integer> accepts){return groups==slots&&groups>0&&visit(0,groups,0,accepts);}
    private static boolean visit(int group,int count,int used,BiPredicate<Integer,Integer> accepts){
        if(group==count)return true;
        for(int i=0;i<count;i++)if((used&(1<<i))==0&&accepts.test(group,i)&&visit(group+1,count,used|(1<<i),accepts))return true;
        return false;
    }
}
