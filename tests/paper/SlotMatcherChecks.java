package io.farmsteadfeast;
import java.util.*;
public final class SlotMatcherChecks {
    public static void main(String[] args){
        int checks=0;
        // Exhaust all 3x3 ingredient/slot compatibility matrices against an
        // independently enumerated permutation oracle, including overlaps.
        for(int bits=0;bits<512;bits++){
            final int mask=bits;boolean expected=false;
            for(int a=0;a<3;a++)for(int b=0;b<3;b++)for(int c=0;c<3;c++)if(a!=b&&b!=c&&a!=c&&((bits>>a)&1)!=0&&((bits>>(3+b))&1)!=0&&((bits>>(6+c))&1)!=0)expected=true;
            if(SlotMatcher.matches(3,3,(g,s)->((mask>>(g*3+s))&1)!=0)!=expected)throw new AssertionError("assignment "+bits);checks++;
        }
        if(SlotMatcher.matches(2,1,(g,s)->true)||SlotMatcher.matches(1,2,(g,s)->true)||SlotMatcher.matches(0,0,(g,s)->true))throw new AssertionError("occupied slot counts");checks+=3;
        System.out.println("SlotMatcher checks passed: "+checks);
    }
}
