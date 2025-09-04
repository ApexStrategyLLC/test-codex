<?php
/**
 * @package     Joomla.Administrator
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Administrator\Model;

\defined('_JEXEC') or die;

use Joomla\CMS\MVC\Model\ListModel;

/**
 * Model to list petition recipients.
 */
class RecipientsModel extends ListModel
{
    protected function getListQuery()
    {
        $db    = $this->getDatabase();
        $query = $db->getQuery(true)
            ->select('*')
            ->from($db->quoteName('#__mipetition_recipients'))
            ->order($db->quoteName('name') . ' ASC');

        return $query;
    }
}
