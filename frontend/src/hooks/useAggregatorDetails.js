import useStatusWiseAlert from "&src/components/feedback/ToastNotifications/useStatusWiseAlert";
import manageAggregatorServices from "&src/services/manageAggregator";
import { useEffect, useState } from "react";
import useToggle from '&src/hooks/useToggle';

const useAggregatorDetails = () => {
  const [aggregatorDetails, setAggregatorDetails] = useState([]);
  const { errorNotification } = useStatusWiseAlert();
  const { value: isLoading, setValue: setShowLoader } = useToggle();

  const fetchAllAggregators = async () => {
    setShowLoader(true);
    try {
      const response = await manageAggregatorServices.getAllAggregators();
      const data = Array.isArray(response?.data) ? response.data : (Array.isArray(response) ? response : []);
      setAggregatorDetails(data);
      setShowLoader(false);
    } catch (error) {
      setShowLoader(false);
      console.warn("[WARN] Failed to fetch aggregators from API:", error);
      errorNotification?.(error?.response?.data?.message || "Failed to load aggregators from server.");
      setAggregatorDetails([]);
    }
  };

  useEffect(() => {
    fetchAllAggregators();
  }, []);

  return {
    aggregatorDetails,
    fetchAllAggregators,
    isLoading,
  };
};

export default useAggregatorDetails;
